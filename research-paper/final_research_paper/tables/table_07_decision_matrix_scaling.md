# Table 7: Context-Aware Format Selection Decision Matrix Across Workload & Network Conditions

| Workload_Tier | Raw_KB | Network | Best_Format | Is_Tie | Overlapping_CI_Tied_Formats | Best_E2E_ms | CI95_Best_ms | JSON_E2E_ms | Gain_vs_JSON_Pct | Regime |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1_5rec | 4.26 | FAST | json_orjson | False | json_orjson | 1.1428 | [1.1349, 1.154] | 1.3167 | 13.21 | cpu_bound |
| T1_5rec | 4.26 | MODERATE | json_orjson | False | json_orjson/json_zstd | 15.4571 | [15.4493, 15.4683] | 15.6311 | 1.11 | cpu_bound |
| T1_5rec | 4.26 | SLOW | json_zstd | False | json_zstd | 51.5999 | [51.5937, 51.6157] | 53.7746 | 4.04 | network_bound |
| T1_5rec | 4.26 | VERY_SLOW | json_zstd | False | json_zstd | 162.94 | [162.9341, 162.9558] | 185.2098 | 12.02 | network_bound |
| T2_25rec | 22.91 | FAST | json_orjson | False | json_orjson | 1.4652 | [1.452, 1.4985] | 2.1773 | 32.7 | cpu_bound |
| T2_25rec | 22.91 | MODERATE | messagepack_gzip | False | messagepack_gzip | 16.8207 | [16.7729, 16.8689] | 17.8666 | 5.85 | network_bound |
| T2_25rec | 22.91 | SLOW | json_zstd | False | json_zstd | 55.6482 | [55.5864, 55.6765] | 69.7592 | 20.23 | network_bound |
| T2_25rec | 22.91 | VERY_SLOW | json_gzip | False | json_gzip | 191.7897 | [191.631, 191.9759] | 338.6856 | 43.37 | network_bound |
| T3_50rec | 45.62 | FAST | json_orjson | False | json_orjson | 2.0719 | [2.0279, 2.1099] | 3.9678 | 47.78 | cpu_bound |
| T3_50rec | 45.62 | MODERATE | messagepack_gzip | False | messagepack_gzip | 18.22 | [17.9554, 18.3053] | 21.3315 | 14.59 | network_bound |
| T3_50rec | 45.62 | SLOW | json_zstd | False | json_zstd/messagepack_gzip | 60.09 | [60.0498, 60.2026] | 89.9685 | 33.21 | network_bound |
| T3_50rec | 45.62 | VERY_SLOW | json_gzip | False | json_gzip | 221.9879 | [221.8814, 222.1851] | 526.338 | 57.82 | network_bound |
| T4_125rec | 113.04 | FAST | json_orjson | False | json_orjson | 4.5787 | [4.4878, 4.7322] | 7.8993 | 42.04 | cpu_bound |
| T4_125rec | 113.04 | MODERATE | Tie (json_zstd/messagepack_gzip) | True | json_zstd/messagepack_gzip | 22.4301 | [22.089, 22.736] | 30.2333 | 25.81 | network_bound |
| T4_125rec | 113.04 | SLOW | json_zstd | False | json_zstd | 70.9574 | [70.6164, 71.2634] | 148.574 | 52.24 | network_bound |
| T4_125rec | 113.04 | VERY_SLOW | Tie (json_zstd/json_gzip) | True | json_zstd/json_gzip | 306.231 | [305.89, 306.537] | 1081.9813 | 71.7 | network_bound |
| T5_250rec | 228.08 | FAST | json_orjson | False | json_orjson | 5.0884 | [4.9402, 5.1843] | 11.7578 | 56.72 | cpu_bound |
| T5_250rec | 228.08 | MODERATE | Tie (messagepack_gzip/json_zstd) | True | messagepack_gzip/json_zstd | 28.38 | [27.4316, 29.4558] | 42.5739 | 33.34 | network_bound |
| T5_250rec | 228.08 | SLOW | json_zstd | False | json_zstd | 89.571 | [89.4095, 89.6415] | 245.7349 | 63.55 | network_bound |
| T5_250rec | 228.08 | VERY_SLOW | json_gzip | False | json_gzip | 443.8163 | [443.7239, 444.086] | 2027.3454 | 78.11 | network_bound |
| T6_500rec | 458.59 | FAST | json_orjson | False | json_orjson | 9.6054 | [9.5184, 10.0228] | 25.9221 | 62.94 | cpu_bound |
| T6_500rec | 458.59 | MODERATE | messagepack_gzip | False | messagepack_gzip | 40.2779 | [40.0881, 40.4387] | 73.7332 | 45.37 | network_bound |
| T6_500rec | 458.59 | SLOW | json_zstd | False | json_zstd | 126.3307 | [126.2151, 126.6582] | 446.8445 | 71.73 | network_bound |
| T6_500rec | 458.59 | VERY_SLOW | json_zstd | False | json_zstd | 712.7844 | [712.6686, 713.1169] | 3927.9573 | 81.85 | network_bound |
| T7_2000rec | 1834.37 | FAST | json_orjson | False | json_orjson | 38.0239 | [37.787, 38.3416] | 92.4037 | 58.85 | cpu_bound |
| T7_2000rec | 1834.37 | MODERATE | json_zstd | False | json_zstd | 107.2427 | [105.6484, 108.3217] | 241.648 | 55.62 | network_bound |
| T7_2000rec | 1834.37 | SLOW | json_zstd | False | json_zstd | 190.9838 | [189.3896, 192.0805] | 1629.091 | 88.28 | network_bound |
| T7_2000rec | 1834.37 | VERY_SLOW | json_zstd | False | json_zstd | 778.395 | [776.8007, 779.4917] | 15253.5206 | 94.9 | network_bound |
