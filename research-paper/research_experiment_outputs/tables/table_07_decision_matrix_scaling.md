# Table 7: Context-Aware Format Selection Decision Matrix Across Workload & Network Conditions

| Workload_Tier | Raw_KB | Network | Best_Format | Best_E2E_ms | JSON_E2E_ms | Gain_vs_JSON_Pct | Regime |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1_5rec | 4.26 | FAST | messagepack | 1.0677 | 1.1943 | 10.6 | cpu_bound |
| T1_5rec | 4.26 | MODERATE | json_gzip | 15.363 | 15.5087 | 0.94 | network_bound |
| T1_5rec | 4.26 | SLOW | json_gzip | 51.4869 | 53.6522 | 4.04 | network_bound |
| T1_5rec | 4.26 | VERY_SLOW | json_gzip | 162.7261 | 185.0874 | 12.08 | network_bound |
| T2_25rec | 22.91 | FAST | messagepack | 1.3562 | 1.9122 | 29.07 | cpu_bound |
| T2_25rec | 22.91 | MODERATE | json_gzip | 16.6488 | 17.6014 | 5.41 | network_bound |
| T2_25rec | 22.91 | SLOW | json_gzip | 55.2582 | 69.4941 | 20.48 | network_bound |
| T2_25rec | 22.91 | VERY_SLOW | json_gzip | 191.3518 | 338.4205 | 43.46 | network_bound |
| T3_50rec | 45.62 | FAST | messagepack | 1.8097 | 2.3386 | 22.62 | cpu_bound |
| T3_50rec | 45.62 | MODERATE | json_gzip | 18.1682 | 19.7023 | 7.79 | network_bound |
| T3_50rec | 45.62 | SLOW | json_gzip | 59.3688 | 88.3392 | 32.79 | network_bound |
| T3_50rec | 45.62 | VERY_SLOW | json_gzip | 221.3752 | 524.7088 | 57.81 | network_bound |
| T4_125rec | 113.04 | FAST | messagepack | 3.0782 | 4.84 | 36.4 | cpu_bound |
| T4_125rec | 113.04 | MODERATE | json_gzip | 24.0366 | 27.174 | 11.55 | balanced |
| T4_125rec | 113.04 | SLOW | json_gzip | 72.4869 | 145.5148 | 50.19 | network_bound |
| T4_125rec | 113.04 | VERY_SLOW | json_gzip | 306.9901 | 1078.922 | 71.55 | network_bound |
| T5_250rec | 228.08 | FAST | messagepack | 5.2651 | 9.6523 | 45.45 | cpu_bound |
| T5_250rec | 228.08 | MODERATE | json_gzip | 30.8178 | 40.4684 | 23.85 | network_bound |
| T5_250rec | 228.08 | SLOW | json_gzip | 91.4217 | 243.6295 | 62.48 | network_bound |
| T5_250rec | 228.08 | VERY_SLOW | json_gzip | 447.4609 | 2025.2399 | 77.91 | network_bound |
| T6_500rec | 458.59 | FAST | messagepack | 11.8068 | 23.9173 | 50.63 | cpu_bound |
| T6_500rec | 458.59 | MODERATE | json_gzip | 52.1546 | 71.7284 | 27.29 | network_bound |
| T6_500rec | 458.59 | SLOW | json_gzip | 137.2242 | 444.8397 | 69.15 | network_bound |
| T6_500rec | 458.59 | VERY_SLOW | json_gzip | 737.9194 | 3925.9525 | 81.2 | network_bound |
| T7_2000rec | 1834.37 | FAST | messagepack | 36.4862 | 66.4196 | 45.07 | cpu_bound |
| T7_2000rec | 1834.37 | MODERATE | undetermined (messagepack -17.25%) | 178.4541 | 215.6639 | 17.25 | undetermined (GZIP IQR 232.44 ms) |
| T7_2000rec | 1834.37 | SLOW | json_gzip | 501.1764 | 1603.1068 | 68.74 | network_bound |
| T7_2000rec | 1834.37 | VERY_SLOW | json_gzip | 2563.738 | 15227.5364 | 83.16 | network_bound |
