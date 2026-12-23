# Measurements for rattlex_io 0.1.0

Linux 6.8.0-155-generic x86_64, AMD EPYC Processor (with IBPB), CPU 3. Rattlex v0.0.4, rustc 1.100.1 (20ddd0171 2026-11-25).

Across 30 alternating pairs the geometric mean of the 20 median Rust/Rattlex time ratios was **0.8739×** (95% interval 0.8520–0.8986×, 10000 bootstrap samples of whole rounds).

Ratios above 1 favor Rattlex. A win requires both the estimate and the lower bound to exceed 1. Time columns show median microseconds for the timed workload, excluding process startup, input preparation and final digest comparison. Each engine had one warmup. The bracketed values are the middle 50% of paired ratios.

| Workload | Block (B) | Rust (µs) | Rattlex (µs) | CPython (µs) | Rust/Rattlex [Q1, Q3] |
|---|---:|---:|---:|---:|---:|
| read | 16 | 5260.991 | 5315.481 | — | 0.9796× [0.9042, 1.0272] |
| read | 256 | 814.085 | 830.922 | — | 1.0117× [0.8482, 1.1860] |
| read | 4096 | 755.071 | 697.007 | — | 1.0892× [0.9697, 1.2674] |
| read | 65536 | 731.156 | 786.444 | — | 0.9377× [0.8953, 1.0801] |
| grow | 16 | 1850.158 | 4791.035 | — | 0.3868× [0.3433, 0.4337] |
| grow | 256 | 736.054 | 998.854 | — | 0.7401× [0.6751, 0.7731] |
| grow | 4096 | 641.934 | 746.505 | — | 0.8868× [0.6895, 1.0353] |
| grow | 65536 | 695.144 | 820.501 | — | 0.8704× [0.8157, 0.9414] |
| reserve | 16 | 1809.312 | 3727.702 | — | 0.4742× [0.4411, 0.5432] |
| reserve | 256 | 748.389 | 799.042 | — | 0.9404× [0.8330, 1.0196] |
| reserve | 4096 | 609.779 | 656.758 | — | 0.9119× [0.8455, 0.9786] |
| reserve | 65536 | 679.640 | 677.515 | — | 1.0190× [0.9240, 1.0505] |
| random | 16 | 11716.258 | 11558.340 | — | 1.0007× [0.7207, 1.2185] |
| random | 256 | 1184.484 | 1165.163 | — | 0.9510× [0.7646, 1.1690] |
| random | 4096 | 397.810 | 400.195 | — | 0.9400× [0.7840, 1.2423] |
| random | 65536 | 350.242 | 365.204 | — | 0.9345× [0.6563, 1.2977] |
| mixed | 16 | 12844.287 | 13121.944 | — | 0.9850× [0.8556, 1.0754] |
| mixed | 256 | 1737.804 | 1783.979 | — | 0.9340× [0.7905, 1.1478] |
| mixed | 4096 | 677.015 | 681.102 | — | 0.9880× [0.8698, 1.2863] |
| mixed | 65536 | 566.134 | 571.047 | — | 0.9583× [0.8440, 1.0369] |
