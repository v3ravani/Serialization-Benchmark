# Table 5: Empirical Break-Even Bandwidth Analysis Across Workload Tiers

| tier | record_count | raw_kb | pair | size_saved_bytes | extra_cpu_ms | breakeven_bandwidth_mbps | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1_5rec | 5 | 4.26 | json_vs_json_gzip | 2803.0 | 0.405 | 55.37 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_vs_messagepack | 250.0 | -0.0585 | nan | DOMINANT_B (smaller & faster CPU) |
| T1_5rec | 5 | 4.26 | messagepack_vs_json_gzip | 2553.0 | 0.4635 | 44.06 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_vs_messagepack_gzip | 2550.0 | 0.1498 | 136.2 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_vs_json_zstd | 2791.0 | 0.1741 | 128.24 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_orjson_vs_json_gzip | 2803.0 | 0.5404 | 41.49 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_orjson_vs_json_zstd | 2791.0 | 0.3096 | 72.12 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_orjson_vs_messagepack_gzip | 2550.0 | 0.2853 | 71.51 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_json_gzip | 18474.0 | 0.7338 | 201.42 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_messagepack | 1193.0 | -0.5727 | nan | DOMINANT_B (smaller & faster CPU) |
| T2_25rec | 25 | 22.91 | messagepack_vs_json_gzip | 17281.0 | 1.3065 | 105.82 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_messagepack_gzip | 17589.0 | 0.1683 | 836.1 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_json_zstd | 18389.0 | 0.4588 | 320.64 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_orjson_vs_json_gzip | 18474.0 | 1.5937 | 92.73 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_orjson_vs_json_zstd | 18389.0 | 1.3188 | 111.55 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_orjson_vs_messagepack_gzip | 17589.0 | 1.0282 | 136.85 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_vs_json_gzip | 38214.0 | 1.2078 | 253.12 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_vs_messagepack | 2429.0 | -1.5372 | nan | DOMINANT_B (smaller & faster CPU) |
| T3_50rec | 50 | 45.62 | messagepack_vs_json_gzip | 35785.0 | 2.745 | 104.29 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_vs_messagepack_gzip | 36758.0 | -0.3068 | nan | DOMINANT_B (smaller & faster CPU) |
| T3_50rec | 50 | 45.62 | json_vs_json_zstd | 37952.0 | 0.0274 | 11062.71 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_orjson_vs_json_gzip | 38214.0 | 3.3318 | 91.76 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_orjson_vs_json_zstd | 37952.0 | 2.1515 | 141.12 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_orjson_vs_messagepack_gzip | 36758.0 | 1.8173 | 161.82 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_json_gzip | 97329.0 | 3.105 | 250.77 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_messagepack | 6306.0 | -2.8566 | nan | DOMINANT_B (smaller & faster CPU) |
| T4_125rec | 125 | 113.04 | messagepack_vs_json_gzip | 91023.0 | 5.9616 | 122.15 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_messagepack_gzip | 94235.0 | 0.3017 | 2498.57 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_json_zstd | 96963.0 | 2.443 | 317.52 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_orjson_vs_json_gzip | 97329.0 | 6.4037 | 121.59 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_orjson_vs_json_zstd | 96963.0 | 5.7418 | 135.1 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_orjson_vs_messagepack_gzip | 94235.0 | 3.6005 | 209.38 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_vs_json_gzip | 198506.0 | 3.8757 | 409.74 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_vs_messagepack | 12625.0 | -8.4989 | nan | DOMINANT_B (smaller & faster CPU) |
| T5_250rec | 250 | 228.08 | messagepack_vs_json_gzip | 185881.0 | 12.3746 | 120.17 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_vs_messagepack_gzip | 192635.0 | -1.9073 | nan | DOMINANT_B (smaller & faster CPU) |
| T5_250rec | 250 | 228.08 | json_vs_json_zstd | 197421.0 | -2.4024 | nan | DOMINANT_B (smaller & faster CPU) |
| T5_250rec | 250 | 228.08 | json_orjson_vs_json_gzip | 198506.0 | 14.3915 | 110.35 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_orjson_vs_json_zstd | 197421.0 | 8.1133 | 194.66 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_orjson_vs_messagepack_gzip | 192635.0 | 8.6085 | 179.02 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_vs_json_gzip | 401171.0 | 5.3087 | 604.55 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_vs_messagepack | 25264.0 | -13.5842 | nan | DOMINANT_B (smaller & faster CPU) |
| T6_500rec | 500 | 458.59 | messagepack_vs_json_gzip | 375907.0 | 18.8929 | 159.17 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_vs_messagepack_gzip | 389521.0 | -4.0101 | nan | DOMINANT_B (smaller & faster CPU) |
| T6_500rec | 500 | 458.59 | json_vs_json_zstd | 402036.0 | -0.2714 | nan | DOMINANT_B (smaller & faster CPU) |
| T6_500rec | 500 | 458.59 | json_orjson_vs_json_gzip | 401171.0 | 21.9755 | 146.04 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_orjson_vs_json_zstd | 402036.0 | 16.3954 | 196.17 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_orjson_vs_messagepack_gzip | 389521.0 | 12.6567 | 246.21 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_vs_json_gzip | 1610311.0 | 38.926 | 330.95 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_vs_messagepack | 101062.0 | -38.1832 | nan | DOMINANT_B (smaller & faster CPU) |
| T7_2000rec | 2000 | 1834.37 | messagepack_vs_json_gzip | 1509249.0 | 77.1092 | 156.58 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_vs_messagepack_gzip | 1564619.0 | 0.9408 | 13305.29 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_vs_json_zstd | 1810697.0 | 6.9267 | 2091.27 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_orjson_vs_json_gzip | 1610311.0 | 90.6969 | 142.04 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_orjson_vs_json_zstd | 1810697.0 | 58.6976 | 246.78 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_orjson_vs_messagepack_gzip | 1564619.0 | 52.7116 | 237.46 | VALID_CROSSOVER |
