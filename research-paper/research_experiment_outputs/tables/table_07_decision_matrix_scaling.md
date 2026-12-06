# Table 7: Format Selection Decision Matrix Across Workload Tiers and Analytic Network Profiles

| Workload_Tier | Raw_KB | Network | Preferred_Format_or_Tie_Set | Is_Tie | Tie_Basis | Best_E2E_ms | CI95_Best_ms | JSON_E2E_ms | Gain_vs_JSON_Pct | Regime |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1_5rec | 4.26 | FAST | orjson | False | 10,000-resample paired bootstrap on 50 matched reps | 1.1428 | [1.1341, 1.154] | 1.3167 | 13.21 | processing_bound |
| T1_5rec | 4.26 | MODERATE | orjson | False | 10,000-resample paired bootstrap on 50 matched reps | 15.4571 | [15.4493, 15.4685] | 15.6311 | 1.11 | processing_bound |
| T1_5rec | 4.26 | SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 51.5999 | [51.5945, 51.6157] | 53.7746 | 4.04 | network_bound |
| T1_5rec | 4.26 | VERY_SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 162.94 | [162.9341, 162.9557] | 185.2098 | 12.02 | network_bound |
| T2_25rec | 22.91 | FAST | orjson | False | 10,000-resample paired bootstrap on 50 matched reps | 1.4652 | [1.452, 1.4985] | 2.1773 | 32.7 | processing_bound |
| T2_25rec | 22.91 | MODERATE | MessagePack+GZIP | False | 10,000-resample paired bootstrap on 50 matched reps | 16.8207 | [16.7729, 16.8689] | 17.8666 | 5.85 | network_bound |
| T2_25rec | 22.91 | SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 55.6483 | [55.5878, 55.6768] | 69.7592 | 20.23 | network_bound |
| T2_25rec | 22.91 | VERY_SLOW | GZIP-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 191.7897 | [191.6309, 191.9758] | 338.6856 | 43.37 | network_bound |
| T3_50rec | 45.62 | FAST | orjson | False | 10,000-resample paired bootstrap on 50 matched reps | 2.0719 | [2.0273, 2.1099] | 3.9678 | 47.78 | processing_bound |
| T3_50rec | 45.62 | MODERATE | MessagePack+GZIP | False | 10,000-resample paired bootstrap on 50 matched reps | 18.22 | [17.9554, 18.3053] | 21.3315 | 14.59 | network_bound |
| T3_50rec | 45.62 | SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 60.09 | [60.0498, 60.2001] | 89.9685 | 33.21 | network_bound |
| T3_50rec | 45.62 | VERY_SLOW | GZIP-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 221.9879 | [221.8824, 222.1815] | 526.3381 | 57.82 | network_bound |
| T4_125rec | 113.04 | FAST | orjson | False | 10,000-resample paired bootstrap on 50 matched reps | 4.5787 | [4.4878, 4.7322] | 7.8993 | 42.04 | processing_bound |
| T4_125rec | 113.04 | MODERATE | Tie (Zstd-JSON, MessagePack+GZIP) | True | 10,000-resample paired bootstrap on 50 matched reps | 22.4301 | [22.089, 22.736] | 30.2333 | 25.81 | network_bound |
| T4_125rec | 113.04 | SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 70.9574 | [70.6164, 71.2634] | 148.574 | 52.24 | network_bound |
| T4_125rec | 113.04 | VERY_SLOW | Tie (Zstd-JSON, GZIP-JSON) | True | 10,000-resample paired bootstrap on 50 matched reps | 306.2311 | [305.89, 306.537] | 1081.9813 | 71.7 | network_bound |
| T5_250rec | 228.08 | FAST | orjson | False | 10,000-resample paired bootstrap on 50 matched reps | 5.0884 | [4.9402, 5.18] | 11.7578 | 56.72 | processing_bound |
| T5_250rec | 228.08 | MODERATE | Tie (MessagePack+GZIP, Zstd-JSON) | True | 10,000-resample paired bootstrap on 50 matched reps | 28.38 | [27.4316, 29.4558] | 42.5739 | 33.34 | network_bound |
| T5_250rec | 228.08 | SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 89.571 | [89.4095, 89.6532] | 245.7349 | 63.55 | network_bound |
| T5_250rec | 228.08 | VERY_SLOW | GZIP-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 443.8163 | [443.7238, 444.086] | 2027.3454 | 78.11 | network_bound |
| T6_500rec | 458.59 | FAST | orjson | False | 10,000-resample paired bootstrap on 50 matched reps | 9.6054 | [9.5184, 10.0124] | 25.9221 | 62.94 | processing_bound |
| T6_500rec | 458.59 | MODERATE | MessagePack+GZIP | False | 10,000-resample paired bootstrap on 50 matched reps | 40.2779 | [40.0883, 40.4387] | 73.7332 | 45.37 | network_bound |
| T6_500rec | 458.59 | SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 126.3307 | [126.2099, 126.6634] | 446.8445 | 71.73 | network_bound |
| T6_500rec | 458.59 | VERY_SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 712.7844 | [712.6687, 713.117] | 3927.9573 | 81.85 | network_bound |
| T7_2000rec | 1834.37 | FAST | orjson | False | 10,000-resample paired bootstrap on 50 matched reps | 38.0239 | [37.8001, 38.3416] | 92.4037 | 58.85 | processing_bound |
| T7_2000rec | 1834.37 | MODERATE | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 107.2427 | [105.6484, 108.3561] | 241.648 | 55.62 | network_bound |
| T7_2000rec | 1834.37 | SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 190.9838 | [189.4139, 192.1005] | 1629.091 | 88.28 | network_bound |
| T7_2000rec | 1834.37 | VERY_SLOW | Zstd-JSON | False | 10,000-resample paired bootstrap on 50 matched reps | 778.395 | [776.8252, 779.4917] | 15253.5206 | 94.9 | network_bound |
