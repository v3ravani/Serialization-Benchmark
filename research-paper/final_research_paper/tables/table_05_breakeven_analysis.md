# Table 5: Empirical Break-Even Bandwidth Analysis Across Workload Tiers

| tier | record_count | raw_kb | pair | size_saved_bytes | extra_cpu_ms | breakeven_bandwidth_mbps | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1_5rec | 5 | 4.26 | json_vs_json_gzip | 2803.0 | 0.5096 | 44.0 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_vs_messagepack | 250.0 | -0.0813 | nan | DOMINANT_B (smaller & faster CPU) |
| T1_5rec | 5 | 4.26 | messagepack_vs_json_gzip | 2553.0 | 0.591 | 34.56 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_vs_messagepack_gzip | 2550.0 | 0.2251 | 90.63 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_vs_json_zstd | 2791.0 | 0.0504 | 443.02 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_orjson_vs_json_gzip | 2803.0 | 0.69 | 32.5 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_orjson_vs_json_zstd | 2791.0 | 0.2307 | 96.76 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_orjson_vs_messagepack_gzip | 2550.0 | 0.4055 | 50.31 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_json_gzip | 18474.0 | 0.8047 | 183.66 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_messagepack | 1193.0 | -0.4653 | nan | DOMINANT_B (smaller & faster CPU) |
| T2_25rec | 25 | 22.91 | messagepack_vs_json_gzip | 17281.0 | 1.27 | 108.85 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_messagepack_gzip | 17589.0 | 0.3888 | 361.96 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_json_zstd | 18389.0 | 0.6004 | 245.02 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_orjson_vs_json_gzip | 18474.0 | 1.5183 | 97.34 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_orjson_vs_json_zstd | 18389.0 | 1.314 | 111.95 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_orjson_vs_messagepack_gzip | 17589.0 | 1.1024 | 127.64 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_vs_json_gzip | 38214.0 | 1.3476 | 226.86 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_vs_messagepack | 2429.0 | -1.3915 | nan | DOMINANT_B (smaller & faster CPU) |
| T3_50rec | 50 | 45.62 | messagepack_vs_json_gzip | 35785.0 | 2.7391 | 104.51 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_vs_messagepack_gzip | 36758.0 | -0.2243 | nan | DOMINANT_B (smaller & faster CPU) |
| T3_50rec | 50 | 45.62 | json_vs_json_zstd | 37952.0 | 0.611 | 496.96 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_orjson_vs_json_gzip | 38214.0 | 3.1494 | 97.07 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_orjson_vs_json_zstd | 37952.0 | 2.4127 | 125.84 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_orjson_vs_messagepack_gzip | 36758.0 | 1.5775 | 186.41 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_json_gzip | 97329.0 | 2.9211 | 266.55 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_messagepack | 6306.0 | -2.7957 | nan | DOMINANT_B (smaller & faster CPU) |
| T4_125rec | 125 | 113.04 | messagepack_vs_json_gzip | 91023.0 | 5.7168 | 127.38 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_messagepack_gzip | 94235.0 | 0.1737 | 4341.38 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_json_zstd | 96963.0 | -0.3258 | nan | DOMINANT_B (smaller & faster CPU) |
| T4_125rec | 125 | 113.04 | json_orjson_vs_json_gzip | 97329.0 | 6.2215 | 125.15 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_orjson_vs_json_zstd | 96963.0 | 2.9746 | 260.77 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_orjson_vs_messagepack_gzip | 94235.0 | 3.4741 | 217.0 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_vs_json_gzip | 198506.0 | 4.3325 | 366.54 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_vs_messagepack | 12625.0 | -4.6778 | nan | DOMINANT_B (smaller & faster CPU) |
| T5_250rec | 250 | 228.08 | messagepack_vs_json_gzip | 185881.0 | 9.0103 | 165.04 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_vs_messagepack_gzip | 192635.0 | 1.2254 | 1257.56 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_vs_json_zstd | 197421.0 | 1.696 | 931.2 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_orjson_vs_json_gzip | 198506.0 | 10.753 | 147.68 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_orjson_vs_json_zstd | 197421.0 | 8.1165 | 194.59 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_orjson_vs_messagepack_gzip | 192635.0 | 7.6459 | 201.56 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_vs_json_gzip | 401171.0 | 7.1933 | 446.16 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_vs_messagepack | 25264.0 | -12.4877 | nan | DOMINANT_B (smaller & faster CPU) |
| T6_500rec | 500 | 458.59 | messagepack_vs_json_gzip | 375907.0 | 19.681 | 152.8 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_vs_messagepack_gzip | 389521.0 | -2.5079 | nan | DOMINANT_B (smaller & faster CPU) |
| T6_500rec | 500 | 458.59 | json_vs_json_zstd | 402036.0 | 1.2604 | 2551.7 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_orjson_vs_json_gzip | 401171.0 | 23.3991 | 137.16 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_orjson_vs_json_zstd | 402036.0 | 17.4662 | 184.14 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_orjson_vs_messagepack_gzip | 389521.0 | 13.6979 | 227.49 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_vs_json_gzip | 1610311.0 | 37.3124 | 345.26 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_vs_messagepack | 101062.0 | -40.3905 | nan | DOMINANT_B (smaller & faster CPU) |
| T7_2000rec | 2000 | 1834.37 | messagepack_vs_json_gzip | 1509249.0 | 77.7029 | 155.39 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_vs_messagepack_gzip | 1564619.0 | -2.2407 | nan | DOMINANT_B (smaller & faster CPU) |
| T7_2000rec | 2000 | 1834.37 | json_vs_json_zstd | 1810697.0 | 10.0046 | 1447.89 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_orjson_vs_json_gzip | 1610311.0 | 91.5494 | 140.72 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_orjson_vs_json_zstd | 1810697.0 | 64.2416 | 225.49 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_orjson_vs_messagepack_gzip | 1564619.0 | 51.9963 | 240.73 | VALID_CROSSOVER |
