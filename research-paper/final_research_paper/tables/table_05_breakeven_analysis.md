# Table 5: Analytic Break-Even Bandwidth Analysis Across Workload Tiers (Total-T_CPU Medians)

| tier | record_count | raw_kb | pair | pair_id | size_saved_bytes | extra_processing_ms | breakeven_bandwidth_mbps | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1_5rec | 5 | 4.26 | JSON vs GZIP-JSON | json_vs_json_gzip | 2803.0 | 0.5504 | 40.74 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | JSON vs MessagePack | json_vs_messagepack | 250.0 | -0.0765 | nan | DOMINANT_B (smaller & faster processing) |
| T1_5rec | 5 | 4.26 | MessagePack vs GZIP-JSON | messagepack_vs_json_gzip | 2553.0 | 0.6269 | 32.58 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | JSON vs MessagePack+GZIP | json_vs_messagepack_gzip | 2550.0 | 0.2467 | 82.69 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | JSON vs Zstd-JSON | json_vs_json_zstd | 2791.0 | 0.0581 | 383.97 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | orjson vs GZIP-JSON | json_orjson_vs_json_gzip | 2803.0 | 0.7244 | 30.96 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | orjson vs Zstd-JSON | json_orjson_vs_json_zstd | 2791.0 | 0.2321 | 96.2 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | orjson vs MessagePack+GZIP | json_orjson_vs_messagepack_gzip | 2550.0 | 0.4206 | 48.5 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | JSON vs GZIP-JSON | json_vs_json_gzip | 18474.0 | 0.8962 | 164.92 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | JSON vs MessagePack | json_vs_messagepack | 1193.0 | -0.4647 | nan | DOMINANT_B (smaller & faster processing) |
| T2_25rec | 25 | 22.91 | MessagePack vs GZIP-JSON | messagepack_vs_json_gzip | 17281.0 | 1.3609 | 101.59 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | JSON vs MessagePack+GZIP | json_vs_messagepack_gzip | 17589.0 | 0.3613 | 389.46 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | JSON vs Zstd-JSON | json_vs_json_zstd | 18389.0 | 0.6002 | 245.08 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | orjson vs GZIP-JSON | json_orjson_vs_json_gzip | 18474.0 | 1.6082 | 91.9 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | orjson vs Zstd-JSON | json_orjson_vs_json_zstd | 18389.0 | 1.3123 | 112.1 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | orjson vs MessagePack+GZIP | json_orjson_vs_messagepack_gzip | 17589.0 | 1.0734 | 131.1 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | JSON vs GZIP-JSON | json_vs_json_gzip | 38214.0 | 1.3618 | 224.49 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | JSON vs MessagePack | json_vs_messagepack | 2429.0 | -1.4815 | nan | DOMINANT_B (smaller & faster processing) |
| T3_50rec | 50 | 45.62 | MessagePack vs GZIP-JSON | messagepack_vs_json_gzip | 35785.0 | 2.8433 | 100.69 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | JSON vs MessagePack+GZIP | json_vs_messagepack_gzip | 36758.0 | -0.1709 | nan | DOMINANT_B (smaller & faster processing) |
| T3_50rec | 50 | 45.62 | JSON vs Zstd-JSON | json_vs_json_zstd | 37952.0 | 0.4831 | 628.47 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | orjson vs GZIP-JSON | json_orjson_vs_json_gzip | 38214.0 | 3.2576 | 93.84 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | orjson vs Zstd-JSON | json_orjson_vs_json_zstd | 37952.0 | 2.379 | 127.63 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | orjson vs MessagePack+GZIP | json_orjson_vs_messagepack_gzip | 36758.0 | 1.725 | 170.47 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | JSON vs GZIP-JSON | json_vs_json_gzip | 97329.0 | 3.1399 | 247.98 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | JSON vs MessagePack | json_vs_messagepack | 6306.0 | -2.8326 | nan | DOMINANT_B (smaller & faster processing) |
| T4_125rec | 125 | 113.04 | MessagePack vs GZIP-JSON | messagepack_vs_json_gzip | 91023.0 | 5.9725 | 121.92 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | JSON vs MessagePack+GZIP | json_vs_messagepack_gzip | 94235.0 | 0.3532 | 2134.13 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | JSON vs Zstd-JSON | json_vs_json_zstd | 96963.0 | -0.0462 | nan | DOMINANT_B (smaller & faster processing) |
| T4_125rec | 125 | 113.04 | orjson vs GZIP-JSON | json_orjson_vs_json_gzip | 97329.0 | 6.4605 | 120.52 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | orjson vs Zstd-JSON | json_orjson_vs_json_zstd | 96963.0 | 3.2743 | 236.9 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | orjson vs MessagePack+GZIP | json_orjson_vs_messagepack_gzip | 94235.0 | 3.6738 | 205.2 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | JSON vs GZIP-JSON | json_vs_json_gzip | 198506.0 | 4.5189 | 351.42 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | JSON vs MessagePack | json_vs_messagepack | 12625.0 | -4.769 | nan | DOMINANT_B (smaller & faster processing) |
| T5_250rec | 250 | 228.08 | MessagePack vs GZIP-JSON | messagepack_vs_json_gzip | 185881.0 | 9.2878 | 160.11 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | JSON vs MessagePack+GZIP | json_vs_messagepack_gzip | 192635.0 | 1.2169 | 1266.4 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | JSON vs Zstd-JSON | json_vs_json_zstd | 197421.0 | 1.7729 | 890.84 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | orjson vs GZIP-JSON | json_orjson_vs_json_gzip | 198506.0 | 11.1883 | 141.94 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | orjson vs Zstd-JSON | json_orjson_vs_json_zstd | 197421.0 | 8.4424 | 187.08 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | orjson vs MessagePack+GZIP | json_orjson_vs_messagepack_gzip | 192635.0 | 7.8863 | 195.41 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | JSON vs GZIP-JSON | json_vs_json_gzip | 401171.0 | 7.1619 | 448.12 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | JSON vs MessagePack | json_vs_messagepack | 25264.0 | -12.4749 | nan | DOMINANT_B (smaller & faster processing) |
| T6_500rec | 500 | 458.59 | MessagePack vs GZIP-JSON | messagepack_vs_json_gzip | 375907.0 | 19.6367 | 153.14 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | JSON vs MessagePack+GZIP | json_vs_messagepack_gzip | 389521.0 | -2.2936 | nan | DOMINANT_B (smaller & faster processing) |
| T6_500rec | 500 | 458.59 | JSON vs Zstd-JSON | json_vs_json_zstd | 402036.0 | 1.115 | 2884.43 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | orjson vs GZIP-JSON | json_orjson_vs_json_gzip | 401171.0 | 23.4785 | 136.69 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | orjson vs Zstd-JSON | json_orjson_vs_json_zstd | 402036.0 | 17.4317 | 184.51 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | orjson vs MessagePack+GZIP | json_orjson_vs_messagepack_gzip | 389521.0 | 14.023 | 222.22 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | JSON vs GZIP-JSON | json_vs_json_gzip | 1610311.0 | 37.2973 | 345.4 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | JSON vs MessagePack | json_vs_messagepack | 101062.0 | -40.0532 | nan | DOMINANT_B (smaller & faster processing) |
| T7_2000rec | 2000 | 1834.37 | MessagePack vs GZIP-JSON | messagepack_vs_json_gzip | 1509249.0 | 77.3505 | 156.09 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | JSON vs MessagePack+GZIP | json_vs_messagepack_gzip | 1564619.0 | -1.8314 | nan | DOMINANT_B (smaller & faster processing) |
| T7_2000rec | 2000 | 1834.37 | JSON vs Zstd-JSON | json_vs_json_zstd | 1810697.0 | 10.4504 | 1386.13 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | orjson vs GZIP-JSON | json_orjson_vs_json_gzip | 1610311.0 | 91.6772 | 140.52 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | orjson vs Zstd-JSON | json_orjson_vs_json_zstd | 1810697.0 | 64.8303 | 223.44 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | orjson vs MessagePack+GZIP | json_orjson_vs_messagepack_gzip | 1564619.0 | 52.5484 | 238.2 | VALID_CROSSOVER |
