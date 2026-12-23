# Preliminary measurements for rattlex_io 0.1.0

Darwin 25.6.0 arm64, unpinned. Rattlex v0.0.4, rustc 1.100.1 (20ddd0171 2026-11-25), CPython 3.12.3.

Across 30 alternating pairs the geometric mean of the 20 median Rust/Rattlex time ratios was **0.3941×** (95% interval 0.3900–0.3975×, 10000 bootstrap samples of whole rounds).

Ratios above 1 favor Rattlex. A win requires both the estimate and the lower bound to exceed 1. Time columns show median microseconds for the timed workload, excluding process startup, input preparation and final digest comparison. Each engine had one warmup. The bracketed values are the middle 50% of paired ratios.

CPython includes interpreter work. It ran separately (3 rounds). It has no equivalent reservation API and does not contribute to the score.

| Workload | Block (B) | Rust (µs) | Rattlex (µs) | CPython (µs) | Rust/Rattlex [Q1, Q3] |
|---|---:|---:|---:|---:|---:|
| read | 16 | 1203.813 | 2581.500 | 6257.000 | 0.4672× [0.4574, 0.4784] |
| read | 256 | 78.354 | 305.500 | 442.166 | 0.2557× [0.2507, 0.2690] |
| read | 4096 | 63.938 | 196.000 | 136.958 | 0.3250× [0.3179, 0.3323] |
| read | 65536 | 64.001 | 171.000 | 92.458 | 0.3751× [0.3689, 0.3867] |
| grow | 16 | 1282.583 | 3713.000 | 7460.875 | 0.3375× [0.3235, 0.3546] |
| grow | 256 | 173.792 | 449.500 | 792.959 | 0.3879× [0.3592, 0.4317] |
| grow | 4096 | 138.833 | 266.500 | 431.750 | 0.5239× [0.5011, 0.5622] |
| grow | 65536 | 134.083 | 201.500 | 392.375 | 0.6620× [0.6217, 0.6861] |
| reserve | 16 | 1005.417 | 3441.500 | — | 0.2905× [0.2842, 0.2969] |
| reserve | 256 | 87.083 | 403.500 | — | 0.2128× [0.2054, 0.2275] |
| reserve | 4096 | 70.501 | 219.000 | — | 0.3310× [0.2874, 0.3508] |
| reserve | 65536 | 72.625 | 178.000 | — | 0.4071× [0.3989, 0.4243] |
| random | 16 | 1064.979 | 3034.000 | 10692.166 | 0.3508× [0.3475, 0.3584] |
| random | 256 | 278.978 | 568.500 | 1458.083 | 0.4946× [0.4839, 0.5200] |
| random | 4096 | 166.875 | 238.000 | 227.125 | 0.7048× [0.6807, 0.7242] |
| random | 65536 | 67.312 | 171.500 | 70.000 | 0.3926× [0.3866, 0.4044] |
| mixed | 16 | 1461.458 | 5211.500 | 28767.041 | 0.2701× [0.2500, 0.2995] |
| mixed | 256 | 277.416 | 738.000 | 2194.459 | 0.3754× [0.3603, 0.3956] |
| mixed | 4096 | 163.229 | 262.500 | 297.500 | 0.6385× [0.6089, 0.6608] |
| mixed | 65536 | 81.438 | 171.000 | 99.250 | 0.4773× [0.4384, 0.5311] |
