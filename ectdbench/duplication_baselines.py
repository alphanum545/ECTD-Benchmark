"""Published broad-duplication scheduling baselines: HCNFD, CPFD and LDLS.

All three algorithms operate on the shared ``Problem`` and ``Schedule`` engine in
``ectdbench.engine``, so every duplicate copy occupies real processor time and
is independently verified by ``validate_schedule``.

References:
  HCNFD: T. Hagras and J. Janecek, "An approach to compile-time task scheduling
    in heterogeneous computing systems," Proc. 33rd International Conference on
    Parallel Processing Workshops (ICPPW), IEEE, 2004, pp. 182-189
    (IEEE 1328016).
  CPFD: Y.-K. Kwok and I. Ahmad, "Dynamic critical-path scheduling: An
    effective technique for allocating task graphs to multiprocessors," IEEE
    TPDS 7(5), 1996, and "Benchmarking and comparison of the task graph
    scheduling algorithms," JPDC 59(3), 1999 (bounded-processor heterogeneous
    instantiation).
  LDLS: H. Guo, J. Zhou and H. Gu, "Limited Duplication-Based List Scheduling
    Algorithm for Heterogeneous Computing System," Micromachines 13(7):1067,
    2022, doi:10.3390/mi13071067.
"""

from __future__ import annotations

import bisect
import heapq

from .baselines import upward_ranks
from .engine import Schedule, optimistic_cost_table, ready_order


def _find_slot_with_extras(schedule, processor, ready_time, duration, extras):
    """Earliest non-overlapping slot on ``processor`` at or after ``ready_time``.

    ``extras`` is a list of tentative ``(start, finish)`` intervals not yet
    committed to ``schedule.events[processor]``.
    """
    candidate = float(ready_time)
    if duration == 0.0:
        return candidate, candidate

    if not schedule.insertion:
        floor = schedule.available[processor]
        for s, f in extras:
            if f > floor:
                floor = f
        if floor > candidate:
            candidate = floor
        return candidate, candidate + duration

    calendar = schedule.events[processor]
    finishes = schedule._finishes[processor]
    length = len(calendar)
    if not extras:
        index = bisect.bisect_right(finishes, candidate)
        while index < length:
            event = calendar[index]
            if candidate + duration <= event.start:
                break
            if candidate < event.finish:
                candidate = event.finish
                index = bisect.bisect_right(finishes, candidate, index)
                continue
            index += 1
        return candidate, candidate + duration

    sorted_extras = sorted(extras)
    while True:
        # Advance past committed calendar conflicts.
        index = bisect.bisect_right(finishes, candidate)
        moved = False
        while index < length:
            event = calendar[index]
            if candidate + duration <= event.start:
                break
            if candidate < event.finish:
                candidate = event.finish
                index = bisect.bisect_right(finishes, candidate, index)
                moved = True
                continue
            index += 1
        # Advance past tentative extra-copy conflicts.
        for es, ef in sorted_extras:
            if candidate + duration <= es:
                break
            if candidate < ef:
                candidate = ef
                moved = True
        if not moved:
            return candidate, candidate + duration


def _ready_time_and_vip(problem, schedule, task, processor, local_finish):
    """Return ``(ready_time, vip_parent, vip_arrival)`` for ``task`` on ``processor``.

    ``local_finish`` maps task -> finish time for tasks already present (either
    committed or tentatively duplicated) on ``processor``. ``vip_parent`` is the
    remote predecessor determining the maximum arrival time (or ``None`` if the
    bottleneck is already local or there are no predecessors).
    """
    ready = 0.0
    vip = None
    vip_arrival = -1.0
    for parent in problem.pred[task]:
        if parent in local_finish:
            arrival = local_finish[parent]
            is_remote = False
        else:
            copies = schedule.copies[parent]
            comm = problem.edges[parent, task]
            arrival = min(c.finish for c in copies) + comm
            # Duplicating a dummy entry or zero-communication parent can never
            # reduce its arrival time and would insert zero-duration copies.
            is_remote = (comm > 0.0 and parent != problem.dummy_entry)
        if arrival > ready:
            ready = arrival
            if is_remote:
                vip = parent
                vip_arrival = arrival
            else:
                vip = None
                vip_arrival = -1.0
        elif arrival == ready and is_remote and vip is None:
            vip = parent
            vip_arrival = arrival
    return ready, vip, vip_arrival


def _evaluate_processor_with_duplication(
    problem,
    schedule,
    task,
    processor,
    proc_local,
    max_dups,
    recursive=False,
):
    """Evaluate placing ``task`` on ``processor`` with selective parent duplication.

    Returns ``(eft, start, dup_plan)`` where ``dup_plan`` is a list of
    ``(parent_task, start, finish)`` tuples in placement order.
    """
    dur_t = problem.w[task][processor]
    local_finish = dict(proc_local)
    base_ready, vip, _ = _ready_time_and_vip(problem, schedule, task, processor, local_finish)
    base_start, base_eft = _find_slot_with_extras(schedule, processor, base_ready, dur_t, ())

    if max_dups <= 0 or vip is None:
        return base_eft, base_start, ()

    best_eft = base_eft
    best_start = base_start
    best_plan = ()

    # Iteratively try duplicating the current bottleneck remote parent (and, if
    # recursive=True, its own bottleneck ancestor chain) onto ``processor``.
    extras = []
    plan = []
    tried = set()

    while len(plan) < max_dups:
        cur_ready, cur_vip, cur_vip_arr = _ready_time_and_vip(
            problem, schedule, task, processor, local_finish
        )
        if cur_vip is None or cur_vip in tried or cur_vip in local_finish:
            break
        tried.add(cur_vip)

        # Build the candidate chain to duplicate onto ``processor``.
        if recursive:
            chain = []
            node = cur_vip
            seen_chain = set()
            while (
                node is not None
                and node not in local_finish
                and node not in seen_chain
                and len(plan) + len(chain) < max_dups
            ):
                seen_chain.add(node)
                chain.append(node)
                _, p_vip, _ = _ready_time_and_vip(
                    problem, schedule, node, processor, local_finish
                )
                node = p_vip
            chain.reverse()  # Ancestors first (precedence-safe).
        else:
            chain = [cur_vip]

        # Quick lower-bound prune: if the target parent's own cost on this
        # processor already meets or exceeds its remote arrival, duplication
        # cannot reduce its arrival time.
        if problem.w[cur_vip][processor] >= cur_vip_arr:
            break

        # Tentatively place the chain in order.
        trial_local = dict(local_finish)
        trial_extras = list(extras)
        trial_additions = []
        chain_ok = True
        for node in chain:
            if node in trial_local:
                continue
            # All predecessors of ``node`` are already scheduled in ``schedule``
            # because tasks are processed in topological order.
            n_ready, _, _ = _ready_time_and_vip(
                problem, schedule, node, processor, trial_local
            )
            n_dur = problem.w[node][processor]
            n_start, n_finish = _find_slot_with_extras(
                schedule, processor, n_ready, n_dur, trial_extras
            )
            trial_local[node] = n_finish
            trial_extras.append((n_start, n_finish))
            trial_additions.append((node, n_start, n_finish))

        if not trial_additions or trial_local[cur_vip] >= cur_vip_arr:
            # Duplicating this parent did not beat its remote arrival.
            break

        # Check resulting EFT of ``task`` on ``processor`` with these copies.
        new_ready, _, _ = _ready_time_and_vip(
            problem, schedule, task, processor, trial_local
        )
        new_start, new_eft = _find_slot_with_extras(
            schedule, processor, new_ready, dur_t, trial_extras
        )

        if new_eft < best_eft - 1e-12:
            best_eft = new_eft
            best_start = new_start
            plan = plan + trial_additions
            extras = trial_extras
            local_finish = trial_local
            best_plan = tuple(plan)
        else:
            # Even if this single parent reduced its own arrival, if another
            # parent is tied at cur_ready we can accept the tentative state only
            # if it strictly reduced cur_vip's arrival and we still have budget
            # to resolve the remaining tied bottleneck parent.
            if new_ready < cur_ready - 1e-12:
                # Ready time improved but processor contention prevented EFT gain.
                break
            # Check if a different remote parent now ties at the same ready time.
            _, next_vip, _ = _ready_time_and_vip(
                problem, schedule, task, processor, trial_local
            )
            if next_vip is not None and next_vip not in tried and len(plan) + len(trial_additions) < max_dups:
                plan = plan + trial_additions
                extras = trial_extras
                local_finish = trial_local
            else:
                break

    return best_eft, best_start, best_plan


def _hcnfd_order(problem):
    """HCNFD listing phase using heterogeneous min-cost EST/ECT/LST/LCT.

    Critical nodes (zero slack under min-cost critical path) and their ancestors
    are prioritized ahead of non-critical branches while strictly preserving
    precedence.
    """
    n = problem.n
    min_w = problem.min_w

    est = [0.0] * n
    ect = [0.0] * n
    for u in problem.topo:
        if problem.pred[u]:
            est[u] = max(ect[p] + problem.edges[p, u] for p in problem.pred[u])
        ect[u] = est[u] + min_w[u]

    cp_len = max(ect) if ect else 0.0
    lst = [0.0] * n
    lct = [cp_len] * n
    for u in reversed(problem.topo):
        if problem.succ[u]:
            lct[u] = min(lst[v] - problem.edges[u, v] for v in problem.succ[u])
        lst[u] = lct[u] - min_w[u]

    tol = max(1e-8, 1e-9 * max(1.0, cp_len))
    is_cn = [abs(lst[u] - est[u]) <= tol for u in range(n)]

    # Bottom-level (b-level) under min_w for tie-breaking.
    blevel = [0.0] * n
    for u in reversed(problem.topo):
        blevel[u] = min_w[u] + max(
            (problem.edges[u, v] + blevel[v] for v in problem.succ[u]),
            default=0.0,
        )

    # Mark CN-parents (ancestors of CNs that are not CNs themselves).
    is_cn_anc = list(is_cn)
    for u in reversed(problem.topo):
        if not is_cn_anc[u] and any(is_cn_anc[v] for v in problem.succ[u]):
            is_cn_anc[u] = True

    # Precedence-safe priority queue: CNs (tier 0), CN ancestors (tier 1),
    # remaining nodes (tier 2), ordered by ascending LST then descending blevel.
    remaining = [len(problem.pred[u]) for u in range(n)]
    ready = []
    for u in problem.topo:
        if remaining[u] == 0:
            tier = 0 if is_cn[u] else (1 if is_cn_anc[u] else 2)
            heapq.heappush(ready, (tier, lst[u], -blevel[u], u))

    order = []
    while ready:
        _, _, _, u = heapq.heappop(ready)
        order.append(u)
        for v in problem.succ[u]:
            remaining[v] -= 1
            if remaining[v] == 0:
                tier = 0 if is_cn[v] else (1 if is_cn_anc[v] else 2)
                heapq.heappush(ready, (tier, lst[v], -blevel[v], v))
    return order


def run_hcnfd(problem, insertion=True, max_dups_per_task=4):
    """HCNFD: Heterogeneous Critical Nodes with Fast Duplicator.

    Identifies heterogeneous critical nodes via min-cost EST/LST slack, orders
    tasks CN-first with precedence safety, and applies fast bottleneck-parent
    duplication across all processors whenever it strictly lowers task EFT.
    """
    order = _hcnfd_order(problem)
    schedule = Schedule(problem, insertion=insertion)
    proc_local = [{} for _ in range(problem.p)]

    for task in order:
        best = None
        for processor in range(problem.p):
            eft, start, dup_plan = _evaluate_processor_with_duplication(
                problem,
                schedule,
                task,
                processor,
                proc_local[processor],
                max_dups=max_dups_per_task,
                recursive=False,
            )
            key = (eft, len(dup_plan), processor)
            if best is None or key < best[0]:
                best = (key, processor, start, eft, dup_plan)

        _, processor, start, eft, dup_plan = best
        for dup_task, ds, df in dup_plan:
            schedule.place(dup_task, processor, duplicate=True, slot=(ds, df))
            proc_local[processor][dup_task] = df
        schedule.place(task, processor, duplicate=False, slot=(start, eft))
        proc_local[processor][task] = eft

    return schedule


def _cpfd_partition_and_order(problem):
    """CPFD CPN/IBN/OBN three-class partitioning and CPN-dominant ordering."""
    n = problem.n
    avg_w = problem.avg_w

    tlevel = [0.0] * n
    for u in problem.topo:
        if problem.pred[u]:
            tlevel[u] = max(
                tlevel[p] + avg_w[p] + problem.edges[p, u]
                for p in problem.pred[u]
            )
    blevel = upward_ranks(problem)

    cp_len = max((tlevel[u] + blevel[u] for u in range(n)), default=0.0)
    tol = max(1e-8, 1e-9 * max(1.0, cp_len))

    # Trace a single deterministic critical path from entry to an exit node.
    cpn = set()
    cur = max(range(n), key=lambda u: (tlevel[u] + blevel[u], -tlevel[u], -u))
    # Walk backward to entry if cur is not entry, or forward from entry.
    cur = problem.entry
    cpn.add(cur)
    while problem.succ[cur]:
        nxt = min(
            problem.succ[cur],
            key=lambda v: (-(tlevel[v] + blevel[v]), -blevel[v], v),
        )
        cpn.add(nxt)
        cur = nxt
    # Include any other zero-slack nodes as CPNs per Kwok & Ahmad.
    for u in range(n):
        if abs((tlevel[u] + blevel[u]) - cp_len) <= tol:
            cpn.add(u)

    # IBN: non-CPN ancestors of CPNs.
    ibn = set()
    for u in reversed(problem.topo):
        if u not in cpn and any((v in cpn or v in ibn) for v in problem.succ[u]):
            ibn.add(u)

    # Build CPN-dominant sequence: emit CPNs in topological order, recursively
    # emitting their unemitted IBN ancestors in descending b-level first; then
    # emit OBNs in precedence-safe descending b-level order.
    emitted = set()
    order = []

    def emit_ancestors(node):
        unemitted = [p for p in problem.pred[node] if p not in emitted]
        unemitted.sort(key=lambda x: (-blevel[x], x))
        for p in unemitted:
            if p not in emitted:
                emit_ancestors(p)
                emitted.add(p)
                order.append(p)

    cpn_topo = [u for u in problem.topo if u in cpn]
    for u in cpn_topo:
        if u in emitted:
            continue
        emit_ancestors(u)
        emitted.add(u)
        order.append(u)

    # Emit remaining OBNs via precedence-safe priority queue (descending blevel).
    obn = [u for u in problem.topo if u not in emitted]
    if obn:
        obn_set = set(obn)
        rem = {u: sum(1 for p in problem.pred[u] if p in obn_set) for u in obn}
        ready = [(-blevel[u], u) for u in obn if rem[u] == 0]
        heapq.heapify(ready)
        while ready:
            _, u = heapq.heappop(ready)
            emitted.add(u)
            order.append(u)
            for v in problem.succ[u]:
                if v in rem:
                    rem[v] -= 1
                    if rem[v] == 0:
                        heapq.heappush(ready, (-blevel[v], v))

    return order, cpn, ibn


def run_cpfd(problem, insertion=True, max_dups_per_task=6):
    """CPFD: Critical Path Fast Duplication (bounded-processor heterogeneous).

    Partitions tasks into CPN (critical path), IBN (in-branch), and OBN
    (out-branch) classes in CPN-dominant order. Applies recursive bottleneck-
    ancestor duplication for CPN and IBN tasks across all bounded processors,
    and pure earliest-finish-time insertion without duplication for OBN tasks.
    """
    order, cpn, ibn = _cpfd_partition_and_order(problem)
    dup_eligible = cpn | ibn
    schedule = Schedule(problem, insertion=insertion)
    proc_local = [{} for _ in range(problem.p)]

    for task in order:
        allow_dup = task in dup_eligible
        best = None
        for processor in range(problem.p):
            eft, start, dup_plan = _evaluate_processor_with_duplication(
                problem,
                schedule,
                task,
                processor,
                proc_local[processor],
                max_dups=max_dups_per_task if allow_dup else 0,
                recursive=allow_dup,
            )
            key = (eft, len(dup_plan), processor)
            if best is None or key < best[0]:
                best = (key, processor, start, eft, dup_plan)

        _, processor, start, eft, dup_plan = best
        for dup_task, ds, df in dup_plan:
            schedule.place(dup_task, processor, duplicate=True, slot=(ds, df))
            proc_local[processor][dup_task] = df
        schedule.place(task, processor, duplicate=False, slot=(start, eft))
        proc_local[processor][task] = eft

    return schedule


def ldls_limits(problem):
    """Return LDLS's ``(level, dp, tdp)`` duplication limits (Eqs. 3, 7, 8).

    ``dp[level]`` is the processor count minus the number of tasks on that
    level. ``tdp[task]`` is the task's out-degree minus one.
    """
    level = [0] * problem.n
    for task in problem.topo:
        if problem.pred[task]:
            level[task] = max(level[parent] for parent in problem.pred[task]) + 1
    dp = [problem.p] * (max(level) + 1)
    for task in range(problem.n):
        dp[level[task]] -= 1
    tdp = [len(problem.succ[task]) - 1 for task in range(problem.n)]
    return level, dp, tdp


def run_ldls(problem, insertion=True):
    """LDLS: PEFT ranking and placement plus limited duplication (Algorithm 1).

    After a task is placed, the remaining processors are visited in increasing
    order of its execution time. It is copied to a processor when the copy
    finishes before the earliest data arrival among successors not yet skipped.
    Otherwise that earliest successor is skipped. Either outcome uses up one
    unit of the task's limit.

    Readings of the paper that affect the result:
      * DP is tested once, on entry to the duplication phase (line 10), as the
        pseudocode has it. The loop itself stops only on TDP (line 21), so a
        level can receive more copies than its DP.
      * Eq. 4 starts a task after the processor's ready time, i.e. append-only.
        ``insertion=True`` uses the suite's shared gap-filling placement
        instead; pass ``insertion=False`` for the literal equation.
      * Line 24 adds successors to the ready list as soon as one parent is
        placed. A task here becomes ready only after all its parents.
    """
    oct_table, _ = optimistic_cost_table(problem)
    ranks = [sum(row) / problem.p for row in oct_table]
    level, dp, tdp = ldls_limits(problem)
    schedule = Schedule(problem, insertion=insertion)

    for task in ready_order(problem, ranks):
        starts, finishes = schedule.earliest_slots(task)
        best = min(
            range(problem.p),
            key=lambda q: (finishes[q] + oct_table[task][q], finishes[q], q),
        )
        primary = schedule.place(task, best, slot=(starts[best], finishes[best]))

        if dp[level[task]] <= 0 or tdp[task] <= 0:
            continue
        # Successors by data arrival time (Eq. 6). Skipping always removes the
        # current minimum, so the skipped set is a prefix of this list. TDP is
        # below the out-degree, so the list cannot run out.
        arrivals = sorted(
            primary.finish + problem.edges[task, child]
            for child in problem.succ[task]
        )
        skipped = 0
        others = sorted(
            (q for q in range(problem.p) if q != best),
            key=lambda q: (problem.w[task][q], q),
        )
        for processor in others:
            # Placing this task elsewhere does not change this processor's slot.
            if finishes[processor] >= arrivals[skipped]:
                skipped += 1
            else:
                schedule.place(task, processor, duplicate=True,
                               slot=(starts[processor], finishes[processor]))
                dp[level[task]] -= 1
            tdp[task] -= 1
            if tdp[task] < 1:
                break

    return schedule


DUPLICATION_BASELINES = {
    "HCNFD": run_hcnfd,
    "CPFD": run_cpfd,
    "LDLS": run_ldls,
}
