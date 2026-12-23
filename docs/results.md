# Measurements for rattlex_io 0.1.0

Linux 6.8.0-155-generic x86_64, AMD EPYC Processor (with IBPB), CPU 3. Rattlex v0.0.4, rustc 1.100.1 (20ddd0171 2026-11-25), CPython 3.12.3.

Across 30 alternating pairs the geometric mean of the 20 median Rust/Rattlex time ratios was **1.8701×** (95% interval 1.8006–1.9376×, 10000 bootstrap samples of whole rounds).

Ratios above 1 favor Rattlex. A win requires both the estimate and the lower bound to exceed 1. Time columns show median microseconds for the timed workload, excluding process startup, input preparation and final digest comparison. Each engine had one warmup. The bracketed values are the middle 50% of paired ratios.

CPython includes interpreter work. It ran separately (3 rounds). It has no equivalent reservation API and does not contribute to the score.

| Workload | Block (B) | Rust (µs) | Rattlex (µs) | CPython (µs) | Rust/Rattlex [Q1, Q3] |
|---|---:|---:|---:|---:|---:|
| read | 16 | 5394.593 | 5281.784 | 24437.277 | 1.0356× [0.9576, 1.0998] |
| read | 256 | 993.524 | 871.597 | 1827.211 | 1.1737× [1.0188, 1.3724] |
| read | 4096 | 856.659 | 706.114 | 1322.912 | 1.2221× [1.0710, 1.3351] |
| read | 65536 | 906.547 | 795.385 | 1083.285 | 1.1344× [1.0325, 1.3237] |
| grow | 16 | 5711.809 | 4923.402 | 27124.458 | 1.1891× [0.9590, 1.2876] |
| grow | 256 | 3906.595 | 1026.580 | 6205.518 | 3.6800× [3.3489, 4.1707] |
| grow | 4096 | 3920.786 | 755.751 | 8027.799 | 5.1446× [4.4198, 5.6743] |
| grow | 65536 | 3799.024 | 853.298 | 8034.893 | 4.5204× [3.7197, 4.9787] |
| reserve | 16 | 5479.949 | 3727.637 | — | 1.4740× [1.3929, 1.6466] |
| reserve | 256 | 3829.837 | 814.085 | — | 4.6413× [4.3564, 5.0842] |
| reserve | 4096 | 3895.691 | 692.504 | — | 5.4566× [5.0131, 6.3935] |
| reserve | 65536 | 3871.219 | 714.349 | — | 5.3284× [4.5461, 5.8981] |
| random | 16 | 13073.764 | 12018.856 | 79236.425 | 1.0974× [0.8779, 1.2160] |
| random | 256 | 1763.822 | 1152.830 | 5457.506 | 1.5797× [1.1689, 2.0300] |
| random | 4096 | 673.644 | 404.243 | 1051.016 | 1.5703× [1.3866, 1.8606] |
| random | 65536 | 608.212 | 370.194 | 738.534 | 1.5911× [1.2842, 1.9582] |
| mixed | 16 | 13723.283 | 13756.125 | 104196.625 | 1.0325× [0.9183, 1.1429] |
| mixed | 256 | 2040.612 | 1834.488 | 8499.977 | 1.1399× [1.0596, 1.2549] |
| mixed | 4096 | 858.708 | 667.497 | 1450.930 | 1.2322× [1.1098, 1.3944] |
| mixed | 65536 | 757.024 | 599.691 | 839.893 | 1.2771× [1.1283, 1.4867] |
