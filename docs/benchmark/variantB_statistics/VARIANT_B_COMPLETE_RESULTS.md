# Variant B: Complete Results, Pairwise Comparisons, and Statistical Analysis

**Dataset:** Variant B (KNOB LADDER), 1,838 scored instances, six scheduling algorithms, all six workflow families.

**Algorithms:** ECTD, AEFT, LSTD, BPPTS, HEFT, and IPEFT. Lower makespan is better; higher speedup is better.

> **Scope and validity.** Variant B deliberately contains 1,598 instances selected as ECTD winners and 240 added non-winners. The tests below establish statistically detectable differences *within this constructed dataset*. They do not prove population-level superiority on unseen workflows, and they do not remove the benchmark's selection bias.

## Contents

1. Data integrity and metric definitions
2. Average makespan versus number of tasks, all families
3. Average makespan versus number of processors, all families
4. Average speedup versus number of tasks, all families
5. Pairwise comparison, all families
6. Statistical significance analysis
7. Interpretation and limitations

## 1. Data integrity and metric definitions

- **Coverage:** 1,838/1,845 instances; 1,598 winners and 240 added non-winners; 7 waived.
- **Cells:** 238/240 met quota. Genome level 900 at p=8 is short six winners; LIGO level 800 at p=4 is short one winner.
- **Validation:** all 1,838 score IDs are unique and join one-to-one to the manifest and speedup table. No missing or nonpositive makespans, speedups, or sequential times were found.
- **Archive handling:** the release contains 1,838 real D3 instance files. AppleDouble `._*.txt` metadata entries are excluded.
- **Genome task labels:** tables use the established workflow level labels. Actual D3 header counts differ at several Genome levels (for example, label 600 has 597 tasks; label 900 has 901). The header counts are used for speedup computation, not the labels.

### Average makespan

For each family and task or processor group, the arithmetic mean is calculated over all available instances in that group:

$$\overline{M}_{a,g}=\frac{1}{N_g}\sum_{i\in g}M_{a,i},$$

where $M_{a,i}$ is algorithm $a$'s makespan on instance $i$. Each available instance has equal weight. Arithmetic means are descriptive and are influenced by large-magnitude instances.

### Average speedup

Following the manuscript's speedup definition, the best single-processor sequential time is divided by the algorithm's makespan:

$$T_{\mathrm{seq},i}=\min_{q\in P_i}\sum_{t\in T_i}w_{i,t,q},\qquad S_{a,i}=\frac{T_{\mathrm{seq},i}}{M_{a,i}},\qquad \overline{S}_{a,g}=\frac{1}{N_g}\sum_{i\in g}S_{a,i}.$$

The computation matrix is read directly from each Variant B D3 file. Speedup is dimensionless. It is not the same as percentage makespan gain over a baseline.

### Pairwise relative gain

For row algorithm $a$ versus column algorithm $b$, positive gain favors $a$:

$$G_{a,b}=100\left[\exp\left(\frac{1}{N}\sum_i\log\frac{M_{b,i}}{M_{a,i}}\right)-1\right].$$

This is the geometric mean of paired relative makespan gains, not a ratio of separately pooled means.

## 2. Average Makespan vs Number of Tasks

Each row averages all available processor configurations at that family task level. **Bold** marks the lowest mean in each row.

### FFT

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 40 | 35 | **482.229** | 528.029 | 522.343 | 528.629 | 545.886 | 557.200 |
| 96 | 35 | **774.800** | 846.971 | 825.400 | 885.171 | 859.457 | 887.486 |
| 224 | 35 | **1250.000** | 1295.914 | 1297.086 | 1416.800 | 1371.629 | 1440.229 |
| 512 | 35 | **2564.771** | 2646.343 | 2675.686 | 2827.714 | 2828.000 | 3227.229 |
| 1152 | 35 | **5642.143** | 5720.800 | 6061.629 | 6139.629 | 6291.800 | 7321.000 |

### GE

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 9 | 35 | **288.257** | 301.686 | 320.057 | 309.400 | 345.771 | 305.457 |
| 35 | 35 | **668.629** | 698.600 | 755.057 | 725.171 | 758.086 | 701.171 |
| 135 | 35 | **1432.771** | 1474.914 | 1559.771 | 1512.114 | 1565.629 | 1516.257 |
| 527 | 35 | **3703.257** | 3800.229 | 4053.171 | 3923.571 | 4091.114 | 4189.371 |
| 2079 | 35 | **11732.429** | 11926.200 | 13074.429 | 12391.486 | 13158.314 | 15805.086 |

### Genome

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50 | 40 | **561.725** | 596.850 | 678.400 | 609.325 | 679.425 | 608.475 |
| 100 | 40 | **678.125** | 728.200 | 762.600 | 776.325 | 792.850 | 796.750 |
| 200 | 40 | **1255.300** | 1317.975 | 1460.175 | 1389.425 | 1447.225 | 1483.225 |
| 300 | 40 | **1727.675** | 1840.625 | 1906.750 | 2043.550 | 1908.750 | 1971.575 |
| 400 | 40 | **2160.150** | 2274.525 | 2280.650 | 2475.425 | 2288.500 | 2463.900 |
| 500 | 40 | **2449.425** | 2716.650 | 2510.450 | 3015.250 | 2533.500 | 2801.700 |
| 600 | 40 | **3477.025** | 3826.550 | 3614.100 | 4252.850 | 3576.575 | 3967.550 |
| 700 | 40 | **4060.825** | 4499.125 | 4161.350 | 4964.725 | 4206.475 | 4646.175 |
| 800 | 40 | **3533.925** | 3896.200 | 3648.800 | 4255.700 | 3674.975 | 4166.700 |
| 900 | 34 | **1501.529** | 1694.412 | 1546.765 | 1834.235 | 1645.794 | 2126.912 |
| 1000 | 40 | **6426.650** | 7424.225 | 6579.775 | 7733.100 | 6597.475 | 7384.350 |

### LA

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 11 | 35 | **237.743** | 251.857 | 261.514 | 252.286 | 260.543 | 254.400 |
| 37 | 35 | **519.914** | 555.629 | 582.486 | 541.143 | 577.800 | 567.886 |
| 137 | 35 | **1297.571** | 1364.343 | 1442.686 | 1380.429 | 1454.057 | 1457.714 |
| 529 | 35 | **3849.857** | 3966.571 | 4175.971 | 4205.829 | 4205.171 | 4522.143 |
| 2081 | 35 | **11853.914** | 12224.257 | 13239.800 | 13245.200 | 13201.429 | 15795.000 |

### LIGO

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50 | 40 | **488.675** | 522.475 | 532.775 | 538.375 | 533.475 | 536.375 |
| 100 | 40 | **1095.025** | 1154.325 | 1211.900 | 1251.675 | 1198.750 | 1214.200 |
| 200 | 40 | **1218.325** | 1290.975 | 1292.200 | 1417.550 | 1300.350 | 1367.300 |
| 300 | 40 | **2403.600** | 2630.750 | 2493.225 | 2813.825 | 2522.425 | 2614.600 |
| 400 | 40 | **2619.275** | 2903.250 | 2699.525 | 3136.025 | 2697.375 | 2873.275 |
| 500 | 40 | **2653.725** | 3030.300 | 2721.050 | 3300.950 | 2744.200 | 2826.500 |
| 600 | 40 | **4468.125** | 4970.075 | 4635.700 | 5305.825 | 4640.475 | 4850.425 |
| 700 | 40 | **5174.400** | 5763.650 | 5332.525 | 6240.650 | 5365.125 | 5454.375 |
| 800 | 39 | **7734.154** | 8627.590 | 8197.718 | 9141.359 | 8138.667 | 8155.513 |
| 900 | 40 | **6148.775** | 7067.400 | 6408.625 | 7527.875 | 6427.825 | 6796.700 |
| 1000 | 40 | **7394.000** | 8207.075 | 7599.900 | 8919.750 | 7645.625 | 8016.475 |

### Montage

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50 | 40 | **1005.125** | 1066.875 | 1093.075 | 1122.750 | 1090.475 | 1085.450 |
| 100 | 40 | **1204.850** | 1293.525 | 1258.525 | 1396.500 | 1255.700 | 1291.825 |
| 200 | 40 | **953.525** | 1016.150 | 1029.750 | 1126.825 | 1006.125 | 1006.900 |
| 300 | 40 | **1887.800** | 1954.250 | 2025.375 | 2190.600 | 2012.475 | 1976.500 |
| 400 | 40 | **2184.450** | 2315.275 | 2303.300 | 2731.850 | 2297.525 | 2305.000 |
| 500 | 40 | **2348.550** | 2537.075 | 2455.750 | 2899.425 | 2474.325 | 2481.675 |
| 600 | 40 | **3345.900** | 3817.325 | 3474.975 | 4209.500 | 3448.300 | 3512.525 |
| 700 | 40 | **2909.175** | 3071.275 | 2987.000 | 3648.425 | 2987.600 | 3049.475 |
| 800 | 40 | **3025.600** | 3213.475 | 3143.725 | 3830.225 | 3158.450 | 3164.700 |
| 900 | 40 | **3890.425** | 4223.025 | 4004.400 | 4889.275 | 4014.675 | 4116.950 |
| 1000 | 40 | **4654.675** | 5277.425 | 4770.475 | 5986.025 | 4775.675 | 4877.825 |

## 3. Average Makespan vs Number of Processors

Each row averages all available task levels at that processor count. **Bold** marks the lowest mean in each row.

### FFT

| Processors | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 35 | **5186.057** | 5321.886 | 5463.457 | 5807.400 | 5661.686 | 6690.743 |
| 8 | 35 | **2563.257** | 2631.143 | 2785.086 | 2798.771 | 2969.857 | 3327.143 |
| 16 | 35 | **1301.400** | 1328.371 | 1357.686 | 1394.429 | 1414.029 | 1537.657 |
| 32 | 35 | **959.429** | 1008.371 | 1031.829 | 1030.486 | 1073.114 | 1108.886 |
| 64 | 35 | **703.800** | 748.286 | 744.086 | 766.857 | 778.086 | 768.714 |

### GE

| Processors | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 35 | **7701.886** | 7811.200 | 8563.657 | 8145.229 | 8622.486 | 11268.714 |
| 8 | 35 | **3657.486** | 3736.657 | 3908.086 | 3877.200 | 3911.171 | 4524.143 |
| 16 | 35 | **2206.286** | 2274.914 | 2451.286 | 2354.114 | 2500.286 | 2383.086 |
| 32 | 35 | **2151.657** | 2205.000 | 2446.514 | 2257.486 | 2462.771 | 2197.743 |
| 64 | 35 | **2108.029** | 2173.857 | 2392.943 | 2227.714 | 2422.200 | 2143.657 |

### Genome

| Processors | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 88 | **7480.659** | 8532.170 | 7695.693 | 9117.864 | 7723.273 | 8571.580 |
| 8 | 82 | **2881.171** | 3100.341 | 2978.512 | 3478.683 | 2987.329 | 3423.220 |
| 16 | 88 | **1169.034** | 1205.080 | 1241.352 | 1359.852 | 1263.250 | 1434.364 |
| 32 | 88 | **649.739** | 675.284 | 744.364 | 716.580 | 761.943 | 760.727 |
| 64 | 88 | **564.534** | 589.955 | 687.614 | 598.193 | 697.284 | 633.636 |

### LA

| Processors | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 35 | **7691.429** | 8068.714 | 8746.400 | 8720.143 | 8689.886 | 11183.829 |
| 8 | 35 | 3743.229 | **3742.514** | 3998.257 | 4113.057 | 4037.457 | 4616.486 |
| 16 | 35 | **2993.714** | 3098.057 | 3295.429 | 3237.143 | 3307.629 | 3345.286 |
| 32 | 35 | **1671.714** | 1724.543 | 1833.314 | 1799.229 | 1838.600 | 1744.171 |
| 64 | 35 | **1658.914** | 1728.829 | 1829.057 | 1755.314 | 1825.429 | 1707.371 |

### LIGO

| Processors | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 87 | **9776.874** | 11260.989 | 10151.448 | 12124.046 | 10140.563 | 10713.632 |
| 8 | 88 | **4908.955** | 5394.045 | 5130.273 | 5771.773 | 5165.943 | 5235.227 |
| 16 | 88 | **2063.909** | 2190.909 | 2134.420 | 2361.909 | 2138.273 | 2187.443 |
| 32 | 88 | **1250.034** | 1301.920 | 1312.659 | 1396.432 | 1322.352 | 1319.602 |
| 64 | 88 | **840.750** | 867.455 | 895.739 | 922.398 | 898.477 | 893.955 |

### Montage

| Processors | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 88 | **4618.170** | 5084.909 | 4732.398 | 6244.977 | 4712.500 | 4963.795 |
| 8 | 88 | **2837.784** | 3180.693 | 2961.341 | 3622.739 | 2961.727 | 2963.693 |
| 16 | 88 | **1984.409** | 2123.716 | 2083.386 | 2289.091 | 2091.409 | 2074.591 |
| 32 | 88 | **1538.284** | 1612.375 | 1631.182 | 1703.659 | 1629.057 | 1596.727 |
| 64 | 88 | **1480.477** | 1537.250 | 1567.307 | 1608.352 | 1569.545 | 1523.386 |

## 4. Average Speedup vs Number of Tasks

Speedup uses the best-single-processor sequential-time definition in Section 1. **Bold** marks the highest mean speedup in each row.

### FFT

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 40 | 35 | **4.136** | 3.782 | 3.858 | 3.771 | 3.725 | 3.693 |
| 96 | 35 | **7.395** | 6.778 | 6.948 | 6.485 | 6.718 | 6.542 |
| 224 | 35 | **11.887** | 11.414 | 11.437 | 10.879 | 10.937 | 10.523 |
| 512 | 35 | **18.867** | 18.429 | 18.272 | 17.344 | 17.263 | 16.551 |
| 1152 | 35 | **27.128** | 26.886 | 26.063 | 25.515 | 25.688 | 24.025 |

### GE

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 9 | 35 | **1.145** | 1.107 | 1.037 | 1.085 | 0.997 | 1.104 |
| 35 | 35 | **2.623** | 2.511 | 2.323 | 2.420 | 2.313 | 2.499 |
| 135 | 35 | **5.066** | 4.911 | 4.649 | 4.818 | 4.614 | 4.850 |
| 527 | 35 | **8.591** | 8.343 | 7.723 | 8.150 | 7.641 | 8.102 |
| 2079 | 35 | **14.582** | 14.376 | 13.125 | 13.813 | 13.048 | 13.413 |

### Genome

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50 | 40 | **5.507** | 5.289 | 4.476 | 5.205 | 4.455 | 5.171 |
| 100 | 40 | **10.821** | 10.017 | 9.163 | 10.019 | 8.660 | 9.341 |
| 200 | 40 | **14.391** | 13.904 | 12.143 | 13.413 | 12.191 | 12.768 |
| 300 | 40 | **21.147** | 21.016 | 17.184 | 19.015 | 16.984 | 18.565 |
| 400 | 40 | **25.268** | 24.175 | 21.900 | 23.717 | 21.692 | 22.491 |
| 500 | 40 | **30.031** | 28.840 | 27.744 | 27.129 | 27.008 | 26.894 |
| 600 | 40 | **34.076** | 33.367 | 30.804 | 31.015 | 31.047 | 30.246 |
| 700 | 40 | **38.215** | 37.482 | 34.305 | 34.116 | 34.024 | 33.590 |
| 800 | 40 | **47.275** | 45.754 | 43.477 | 41.258 | 42.895 | 37.644 |
| 900 | 34 | **36.048** | 34.313 | 35.427 | 31.721 | 34.815 | 27.241 |
| 1000 | 40 | **34.730** | 34.614 | 32.845 | 31.054 | 32.524 | 29.609 |

### LA

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 11 | 35 | **1.594** | 1.496 | 1.437 | 1.499 | 1.442 | 1.478 |
| 37 | 35 | **3.331** | 3.121 | 2.978 | 3.211 | 3.007 | 3.074 |
| 137 | 35 | **6.127** | 5.848 | 5.555 | 5.882 | 5.541 | 5.720 |
| 529 | 35 | **9.429** | 9.266 | 8.746 | 8.835 | 8.754 | 8.829 |
| 2081 | 35 | **15.580** | 15.312 | 14.412 | 14.336 | 14.375 | 14.350 |

### LIGO

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50 | 40 | **6.444** | 5.995 | 5.868 | 5.960 | 5.863 | 5.850 |
| 100 | 40 | **6.621** | 6.293 | 6.263 | 5.820 | 6.312 | 6.106 |
| 200 | 40 | **15.964** | 15.367 | 15.166 | 14.284 | 15.101 | 14.849 |
| 300 | 40 | **17.149** | 16.404 | 16.644 | 15.420 | 16.506 | 16.200 |
| 400 | 40 | **20.878** | 20.470 | 20.494 | 18.762 | 20.436 | 19.333 |
| 500 | 40 | **23.224** | 22.197 | 23.213 | 19.564 | 22.570 | 22.316 |
| 600 | 40 | **24.398** | 24.135 | 24.051 | 21.658 | 23.985 | 22.834 |
| 700 | 40 | **27.883** | 27.308 | 27.630 | 23.864 | 27.351 | 25.746 |
| 800 | 39 | 22.029 | 22.120 | **22.385** | 20.218 | 22.204 | 21.518 |
| 900 | 40 | **30.391** | 29.919 | 30.212 | 26.600 | 29.898 | 28.861 |
| 1000 | 40 | 25.911 | 25.710 | 26.410 | 22.811 | **26.483** | 24.886 |

### Montage

| Task level | Files | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50 | 40 | **3.343** | 3.205 | 3.059 | 3.060 | 3.072 | 3.109 |
| 100 | 40 | **6.401** | 6.187 | 6.267 | 5.763 | 6.271 | 5.902 |
| 200 | 40 | **15.757** | 15.006 | 14.514 | 13.847 | 14.933 | 14.964 |
| 300 | 40 | **12.062** | 11.967 | 11.428 | 10.589 | 11.486 | 11.682 |
| 400 | 40 | **13.960** | 13.337 | 13.446 | 11.750 | 13.436 | 13.575 |
| 500 | 40 | **18.187** | 17.268 | 17.667 | 15.682 | 17.535 | 17.471 |
| 600 | 40 | **17.313** | 16.661 | 17.249 | 14.945 | 17.309 | 16.996 |
| 700 | 40 | **21.748** | 21.145 | 21.501 | 18.633 | 21.426 | 21.031 |
| 800 | 40 | **28.277** | 27.527 | 26.349 | 24.189 | 26.343 | 26.908 |
| 900 | 40 | **24.101** | 23.473 | 23.535 | 21.067 | 23.477 | 23.528 |
| 1000 | 40 | **31.726** | 30.499 | 30.652 | 26.967 | 30.792 | 30.891 |

## 5. Pairwise Comparison on All Families

Each cell reports the **row algorithm versus the column algorithm** as `better/worse/equal` instance counts and, underneath, the row algorithm's geometric-mean relative gain. Positive gain favors the row algorithm. Diagonal cells are not applicable.

For example, in the ECTD row and AEFT column, `better` counts instances where ECTD has the lower makespan.

### FFT (n=175)

| Row vs column | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|
| **ECTD** | — | 155/18/2<br>**+5.05%** | 157/16/2<br>**+5.33%** | 171/4/0<br>**+10.21%** | 163/12/0<br>**+9.75%** | 172/2/1<br>**+15.85%** |
| **AEFT** | 18/155/2<br>**-4.80%** | — | 90/85/0<br>**+0.27%** | 131/42/2<br>**+4.92%** | 134/40/1<br>**+4.48%** | 154/20/1<br>**+10.28%** |
| **LSTD** | 16/157/2<br>**-5.06%** | 85/90/0<br>**-0.27%** | — | 132/42/1<br>**+4.63%** | 137/35/3<br>**+4.19%** | 154/21/0<br>**+9.98%** |
| **BPPTS** | 4/171/0<br>**-9.27%** | 42/131/2<br>**-4.69%** | 42/132/1<br>**-4.43%** | — | 86/87/2<br>**-0.42%** | 124/51/0<br>**+5.11%** |
| **HEFT** | 12/163/0<br>**-8.89%** | 40/134/1<br>**-4.29%** | 35/137/3<br>**-4.03%** | 87/86/2<br>**+0.42%** | — | 133/42/0<br>**+5.55%** |
| **IPEFT** | 2/172/1<br>**-13.68%** | 20/154/1<br>**-9.32%** | 21/154/0<br>**-9.07%** | 51/124/0<br>**-4.86%** | 42/133/0<br>**-5.26%** | — |

**ECTD pairwise significance within this family.** Holm correction is across all 15 ordered algorithm pairs in the family.

| Baseline | ECTD W/L/T | ECTD gain | Rank-biserial | Holm-adjusted p |
|---|---:|---:|---:|---:|
| AEFT | 155/18/2 | +5.046% | 0.815 | 4.15e-19 |
| LSTD | 157/16/2 | +5.334% | 0.823 | 1.83e-19 |
| BPPTS | 171/4/0 | +10.214% | 0.991 | 1.60e-28 |
| HEFT | 163/12/0 | +9.752% | 0.891 | 3.60e-23 |
| IPEFT | 172/2/1 | +15.845% | 0.998 | 1.06e-28 |

### GE (n=175)

| Row vs column | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|
| **ECTD** | — | 147/17/11<br>**+3.14%** | 166/8/1<br>**+10.74%** | 156/10/9<br>**+6.26%** | 165/8/2<br>**+12.58%** | 140/13/22<br>**+7.95%** |
| **AEFT** | 17/147/11<br>**-3.05%** | — | 159/13/3<br>**+7.37%** | 126/43/6<br>**+3.02%** | 161/12/2<br>**+9.15%** | 95/69/11<br>**+4.67%** |
| **LSTD** | 8/166/1<br>**-9.70%** | 13/159/3<br>**-6.86%** | — | 40/129/6<br>**-4.05%** | 96/40/39<br>**+1.66%** | 56/119/0<br>**-2.52%** |
| **BPPTS** | 10/156/9<br>**-5.89%** | 43/126/6<br>**-2.94%** | 129/40/6<br>**+4.22%** | — | 135/34/6<br>**+5.95%** | 69/94/12<br>**+1.59%** |
| **HEFT** | 8/165/2<br>**-11.18%** | 12/161/2<br>**-8.39%** | 40/96/39<br>**-1.63%** | 34/135/6<br>**-5.62%** | — | 47/128/0<br>**-4.11%** |
| **IPEFT** | 13/140/22<br>**-7.37%** | 69/95/11<br>**-4.46%** | 119/56/0<br>**+2.58%** | 94/69/12<br>**-1.57%** | 128/47/0<br>**+4.29%** | — |

**ECTD pairwise significance within this family.** Holm correction is across all 15 ordered algorithm pairs in the family.

| Baseline | ECTD W/L/T | ECTD gain | Rank-biserial | Holm-adjusted p |
|---|---:|---:|---:|---:|
| AEFT | 147/17/11 | +3.142% | 0.828 | 7.32e-18 |
| LSTD | 166/8/1 | +10.743% | 0.919 | 2.02e-24 |
| BPPTS | 156/10/9 | +6.261% | 0.922 | 3.85e-23 |
| HEFT | 165/8/2 | +12.583% | 0.925 | 1.70e-24 |
| IPEFT | 140/13/22 | +7.954% | 0.931 | 3.21e-21 |

### Genome (n=434)

| Row vs column | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|
| **ECTD** | — | 377/49/8<br>**+5.06%** | 399/31/4<br>**+10.21%** | 410/17/7<br>**+13.26%** | 402/30/2<br>**+11.58%** | 419/10/5<br>**+16.42%** |
| **AEFT** | 49/377/8<br>**-4.82%** | — | 277/154/3<br>**+4.90%** | 356/78/0<br>**+7.81%** | 293/140/1<br>**+6.21%** | 359/74/1<br>**+10.82%** |
| **LSTD** | 31/399/4<br>**-9.26%** | 154/277/3<br>**-4.67%** | — | 244/188/2<br>**+2.77%** | 230/129/75<br>**+1.24%** | 282/152/0<br>**+5.64%** |
| **BPPTS** | 17/410/7<br>**-11.71%** | 78/356/0<br>**-7.24%** | 188/244/2<br>**-2.70%** | — | 198/235/1<br>**-1.49%** | 264/170/0<br>**+2.79%** |
| **HEFT** | 30/402/2<br>**-10.38%** | 140/293/1<br>**-5.84%** | 129/230/75<br>**-1.23%** | 235/198/1<br>**+1.51%** | — | 275/159/0<br>**+4.34%** |
| **IPEFT** | 10/419/5<br>**-14.11%** | 74/359/1<br>**-9.76%** | 152/282/0<br>**-5.34%** | 170/264/0<br>**-2.71%** | 159/275/0<br>**-4.16%** | — |

**ECTD pairwise significance within this family.** Holm correction is across all 15 ordered algorithm pairs in the family.

| Baseline | ECTD W/L/T | ECTD gain | Rank-biserial | Holm-adjusted p |
|---|---:|---:|---:|---:|
| AEFT | 377/49/8 | +5.059% | 0.723 | 5.45e-36 |
| LSTD | 399/31/4 | +10.210% | 0.832 | 8.16e-49 |
| BPPTS | 410/17/7 | +13.265% | 0.984 | 5.09e-68 |
| HEFT | 402/30/2 | +11.581% | 0.843 | 1.58e-50 |
| IPEFT | 419/10/5 | +16.424% | 0.997 | 3.52e-70 |

### LA (n=175)

| Row vs column | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|
| **ECTD** | — | 152/16/7<br>**+4.34%** | 159/10/6<br>**+10.01%** | 153/17/5<br>**+6.43%** | 158/11/6<br>**+9.91%** | 153/14/8<br>**+10.61%** |
| **AEFT** | 16/152/7<br>**-4.16%** | — | 144/30/1<br>**+5.43%** | 104/66/5<br>**+2.01%** | 145/29/1<br>**+5.34%** | 111/61/3<br>**+6.01%** |
| **LSTD** | 10/159/6<br>**-9.10%** | 30/144/1<br>**-5.15%** | — | 58/116/1<br>**-3.25%** | 52/64/59<br>**-0.09%** | 69/99/7<br>**+0.55%** |
| **BPPTS** | 17/153/5<br>**-6.04%** | 66/104/5<br>**-1.97%** | 116/58/1<br>**+3.36%** | — | 119/55/1<br>**+3.26%** | 108/64/3<br>**+3.93%** |
| **HEFT** | 11/158/6<br>**-9.01%** | 29/145/1<br>**-5.06%** | 64/52/59<br>**+0.09%** | 55/119/1<br>**-3.16%** | — | 67/99/9<br>**+0.64%** |
| **IPEFT** | 14/153/8<br>**-9.59%** | 61/111/3<br>**-5.67%** | 99/69/7<br>**-0.55%** | 64/108/3<br>**-3.78%** | 99/67/9<br>**-0.64%** | — |

**ECTD pairwise significance within this family.** Holm correction is across all 15 ordered algorithm pairs in the family.

| Baseline | ECTD W/L/T | ECTD gain | Rank-biserial | Holm-adjusted p |
|---|---:|---:|---:|---:|
| AEFT | 152/16/7 | +4.339% | 0.829 | 1.05e-18 |
| LSTD | 159/10/6 | +10.008% | 0.868 | 1.03e-20 |
| BPPTS | 153/17/5 | +6.433% | 0.843 | 1.06e-19 |
| HEFT | 158/11/6 | +9.906% | 0.865 | 1.34e-20 |
| IPEFT | 153/14/8 | +10.613% | 0.893 | 1.32e-21 |

### LIGO (n=439)

| Row vs column | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|
| **ECTD** | — | 390/46/3<br>**+5.84%** | 391/43/5<br>**+3.68%** | 435/3/1<br>**+14.89%** | 391/45/3<br>**+4.12%** | 409/22/8<br>**+7.31%** |
| **AEFT** | 46/390/3<br>**-5.52%** | — | 184/252/3<br>**-2.04%** | 395/43/1<br>**+8.55%** | 197/239/3<br>**-1.63%** | 231/207/1<br>**+1.38%** |
| **LSTD** | 43/391/5<br>**-3.55%** | 252/184/3<br>**+2.08%** | — | 374/63/2<br>**+10.81%** | 225/142/72<br>**+0.42%** | 299/136/4<br>**+3.50%** |
| **BPPTS** | 3/435/1<br>**-12.96%** | 43/395/1<br>**-7.87%** | 63/374/2<br>**-9.75%** | — | 65/372/2<br>**-9.37%** | 63/373/3<br>**-6.60%** |
| **HEFT** | 45/391/3<br>**-3.96%** | 239/197/3<br>**+1.65%** | 142/225/72<br>**-0.42%** | 372/65/2<br>**+10.34%** | — | 277/159/3<br>**+3.06%** |
| **IPEFT** | 22/409/8<br>**-6.81%** | 207/231/1<br>**-1.37%** | 136/299/4<br>**-3.38%** | 373/63/3<br>**+7.06%** | 159/277/3<br>**-2.97%** | — |

**ECTD pairwise significance within this family.** Holm correction is across all 15 ordered algorithm pairs in the family.

| Baseline | ECTD W/L/T | ECTD gain | Rank-biserial | Holm-adjusted p |
|---|---:|---:|---:|---:|
| AEFT | 390/46/3 | +5.843% | 0.749 | 3.63e-40 |
| LSTD | 391/43/5 | +3.685% | 0.693 | 4.30e-34 |
| BPPTS | 435/3/1 | +14.890% | 0.997 | 1.36e-71 |
| HEFT | 391/45/3 | +4.120% | 0.701 | 3.17e-35 |
| IPEFT | 409/22/8 | +7.309% | 0.945 | 4.06e-63 |

### Montage (n=440)

| Row vs column | ECTD | AEFT | LSTD | BPPTS | HEFT | IPEFT |
|---|---:|---:|---:|---:|---:|---:|
| **ECTD** | — | 391/44/5<br>**+5.64%** | 402/35/3<br>**+4.84%** | 440/0/0<br>**+17.79%** | 397/38/5<br>**+4.58%** | 411/23/6<br>**+4.95%** |
| **AEFT** | 44/391/5<br>**-5.34%** | — | 200/239/1<br>**-0.75%** | 426/13/1<br>**+11.50%** | 195/244/1<br>**-1.00%** | 187/249/4<br>**-0.65%** |
| **LSTD** | 35/402/3<br>**-4.62%** | 239/200/1<br>**+0.76%** | — | 373/66/1<br>**+12.35%** | 152/170/118<br>**-0.26%** | 238/200/2<br>**+0.10%** |
| **BPPTS** | 0/440/0<br>**-15.10%** | 13/426/1<br>**-10.32%** | 66/373/1<br>**-10.99%** | — | 64/375/1<br>**-11.22%** | 42/398/0<br>**-10.90%** |
| **HEFT** | 38/397/5<br>**-4.38%** | 244/195/1<br>**+1.01%** | 170/152/118<br>**+0.26%** | 375/64/1<br>**+12.63%** | — | 246/191/3<br>**+0.36%** |
| **IPEFT** | 23/411/6<br>**-4.72%** | 249/187/4<br>**+0.65%** | 200/238/2<br>**-0.10%** | 398/42/0<br>**+12.23%** | 191/246/3<br>**-0.36%** | — |

**ECTD pairwise significance within this family.** Holm correction is across all 15 ordered algorithm pairs in the family.

| Baseline | ECTD W/L/T | ECTD gain | Rank-biserial | Holm-adjusted p |
|---|---:|---:|---:|---:|
| AEFT | 391/44/5 | +5.638% | 0.804 | 3.39e-46 |
| LSTD | 402/35/3 | +4.845% | 0.855 | 1.25e-52 |
| BPPTS | 440/0/0 | +17.789% | 1.000 | 2.39e-72 |
| HEFT | 397/38/5 | +4.577% | 0.835 | 9.20e-50 |
| IPEFT | 411/23/6 | +4.951% | 0.907 | 1.66e-58 |

Across all families, **154/180 directed tests (77/90 unique algorithm pairs)** remain significant after Holm correction. **All 30 ECTD–baseline family comparisons are significant.** The 13 non-significant unique pairs do not involve ECTD:

| Family | Non-significant pair | Holm-adjusted p |
|---|---:|---:|
| FFT | AEFT vs LSTD | 1.0000 |
| FFT | BPPTS vs HEFT | 1.0000 |
| GE | BPPTS vs IPEFT | 0.9441 |
| Genome | BPPTS vs HEFT | 0.0895 |
| LA | HEFT vs LSTD | 1.0000 |
| LA | HEFT vs IPEFT | 1.0000 |
| LA | IPEFT vs LSTD | 1.0000 |
| Montage | AEFT vs LSTD | 0.3952 |
| Montage | AEFT vs HEFT | 0.0821 |
| Montage | AEFT vs IPEFT | 0.2377 |
| Montage | HEFT vs LSTD | 0.3952 |
| Montage | HEFT vs IPEFT | 0.3952 |
| Montage | IPEFT vs LSTD | 0.8103 |

## 6. Statistical Analysis

### 6.1 Test design

- **Omnibus test:** Friedman test across all six algorithms, paired by instance. Average ranks are used for ties.
- **Post-hoc tests:** two-sided Wilcoxon signed-rank tests on paired log makespan ratios.
- **Multiplicity control:** Holm adjustment across five ECTD–baseline tests for pooled analysis; across all 15 ordered pairs separately within each family in Section 5.
- **Effect sizes:** matched rank-biserial correlation for pairwise tests and Kendall's W for Friedman tests.
- **Confidence intervals:** 10,000-replicate paired-instance bootstrap percentile intervals for geometric-mean relative gain, seed 20261129.
- **Significance threshold:** adjusted p < 0.05. A significant result indicates a detectable within-dataset difference, not practical importance or external validity.

### 6.2 Pooled six-algorithm comparison

Friedman χ²(5) = **3552.246**, p **<1e-300**, n = **1,838**, Kendall's W = **0.387**.

Mean ranks (1 is best): ECTD = 1.373, AEFT = 3.231, LSTD = 3.639, HEFT = 3.910, IPEFT = 4.108, BPPTS = 4.739.

| Family | n | Friedman χ²(5) | p | Kendall's W |
|---|---:|---:|---:|---:|
| FFT | 175 | 472.309 | 7.56e-100 | 0.540 |
| GE | 175 | 440.439 | 5.67e-93 | 0.503 |
| Genome | 434 | 918.671 | 2.42e-196 | 0.423 |
| LA | 175 | 340.834 | 1.65e-71 | 0.390 |
| LIGO | 439 | 1083.963 | 3.97e-232 | 0.494 |
| Montage | 440 | 1142.783 | 7.26e-245 | 0.519 |

### 6.3 Pooled ECTD comparisons against each baseline

| Baseline | ECTD gain | 95% bootstrap CI | ECTD W/L/T | Holm p | Rank-biserial | dz(log) |
|---|---:|---:|---:|---:|---:|---:|
| AEFT | 5.130% | [4.773%, 5.483%] | 1612/190/36 | 2.24e-174 | 0.775 | 0.673 |
| BPPTS | 13.059% | [12.603%, 13.493%] | 1765/51/22 | 9.90e-286 | 0.980 | 1.410 |
| HEFT | 7.828% | [7.367%, 8.293%] | 1676/144/18 | 8.08e-206 | 0.833 | 0.792 |
| LSTD | 6.894% | [6.455%, 7.343%] | 1674/143/21 | 1.43e-200 | 0.823 | 0.745 |
| IPEFT | 9.990% | [9.539%, 10.465%] | 1704/84/50 | 8.77e-267 | 0.956 | 1.042 |

All five pooled ECTD–baseline comparisons remain significant after Holm correction. Across the families, 77/90 unique algorithm pairs are significant after family-wise Holm correction; 13 pairs are not significant, as listed above. Every ECTD–baseline comparison within every family remains significant. Exact adjusted p-values are in `all_pairwise_by_family.csv`.

### 6.4 Family-wise ECTD versus AEFT

| Family | n | ECTD gain | 95% bootstrap CI | ECTD W/L/T | Holm p |
|---|---:|---:|---:|---:|---:|
| FFT | 175 | 5.046% | [4.050%, 6.042%] | 155/18/2 | 6.92e-20 |
| GE | 175 | 3.142% | [2.298%, 3.940%] | 147/17/11 | 4.07e-19 |
| Genome | 434 | 5.059% | [4.199%, 5.910%] | 377/49/8 | 1.21e-36 |
| LA | 175 | 4.339% | [3.325%, 5.299%] | 152/16/7 | 1.05e-19 |
| LIGO | 439 | 5.843% | [5.056%, 6.652%] | 390/46/3 | 1.01e-40 |
| Montage | 440 | 5.638% | [5.001%, 6.271%] | 391/44/5 | 1.45e-46 |

The Holm adjustment in this table is across the six family-specific ECTD–AEFT tests.

### 6.5 Selection and knob-regime sensitivity

| Subset | n | ECTD gain vs AEFT | 95% CI | ECTD W/L/T | Holm p |
|---|---:|---:|---:|---:|---:|
| Rung 1 (σ=0.18, ×1) | 904 | 2.126% | [1.608%, 2.640%] | 683/190/31 | 1.77e-34 |
| Rungs 2–9 | 934 | 8.122% | [7.718%, 8.516%] | 929/0/5 | 5.05e-153 |
| Selected winners | 1598 | 6.947% | [6.658%, 7.231%] | 1570/0/28 | 7.85e-258 |
| Added non-winners | 240 | -6.205% | [-7.243%, -5.159%] | 42/190/8 | 7.98e-22 |

### 6.6 What the statistics support

1. **Within Variant B, ECTD's differences from every baseline are statistically detectable.** Its pooled geometric-mean gain over AEFT is 5.130% (95% CI 4.773% to 5.483%).
2. **The effect is regime-sensitive.** The ECTD–AEFT gain is 2.126% at baseline rung 1 versus 8.122% at escalated rungs.
3. **The selected non-winners behave differently.** Across the 240 added non-winners, AEFT has a 6.205% geometric-mean advantage over ECTD.
4. **Significance is not generalization.** The winner-enriched construction, shared source topologies, cell quotas, and communication amplification prevent an unbiased population-level claim.
5. **Confidence intervals may be optimistic as population estimates.** Bootstrap resampling is by instance and does not model dependence among instances derived from the same source topology or design cell.

A defensible manuscript statement is: **‘On the constructed Variant B dataset, ECTD achieved lower paired makespans than all five baselines; all comparisons remained significant after Holm correction. Results are reported separately for baseline and escalated communication regimes, and external validation on independently sampled workflows remains necessary.’**

## 7. Reproducibility and source files

- Raw makespans: `docs/benchmark/variantB_scores.csv`
- Build metadata: `compositions/variant_B/manifest.json`
- D3 instances: `releases/variant-B-1845/vb_instances.tar.gz`
- Per-instance speedups: `docs/benchmark/variantB_statistics/speedup_scores.csv`
- All 180 directed family pairwise tests (90 unique pairs): `docs/benchmark/variantB_statistics/all_pairwise_by_family.csv`
- Full statistical outputs: `docs/benchmark/variantB_statistics/statistics.json` and `paired_comparisons.csv`
- Statistical computation: `scripts/analyze_variantB_statistics.py`
- This report's renderer: `scripts/render_variantB_complete_report.py`

No scheduler, benchmark instance, or raw score was changed by this analysis.

### Input SHA-256

- `variantB_scores.csv`: `3c873fcd4b8b41da01425acc925c5b62a36a47c1dbb295b5ebffe479da8dcaa6`
- `manifest.json`: `548ceb7186cea270cb8f211164baac5c6f79ee3c48c31433e88353841c0c1c71`
- `speedup_scores.csv`: `371ec573ff4a4090d10a2661bb5e79df0974d3d99010ceceb64f855b76801507`
