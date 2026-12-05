# Table 5: Empirical Break-Even Bandwidth Analysis Across Workload Tiers

| tier | record_count | raw_kb | pair | size_saved_bytes | extra_cpu_ms | breakeven_bandwidth_mbps | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1_5rec | 5 | 4.26 | json_vs_json_gzip | 2805.0 | 0.0787 | 285.26 | VALID_CROSSOVER |
| T1_5rec | 5 | 4.26 | json_vs_messagepack | 250.0 | -0.1246 | nan | DOMINANT_B (smaller & faster CPU) |
| T1_5rec | 5 | 4.26 | messagepack_vs_json_gzip | 2555.0 | 0.2033 | 100.55 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_json_gzip | 18449.0 | 0.5234 | 282.01 | VALID_CROSSOVER |
| T2_25rec | 25 | 22.91 | json_vs_messagepack | 1193.0 | -0.5464 | nan | DOMINANT_B (smaller & faster CPU) |
| T2_25rec | 25 | 22.91 | messagepack_vs_json_gzip | 17256.0 | 1.0697 | 129.05 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_vs_json_gzip | 38106.0 | 1.5144 | 201.3 | VALID_CROSSOVER |
| T3_50rec | 50 | 45.62 | json_vs_messagepack | 2429.0 | -0.5095 | nan | DOMINANT_B (smaller & faster CPU) |
| T3_50rec | 50 | 45.62 | messagepack_vs_json_gzip | 35677.0 | 2.0239 | 141.03 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_json_gzip | 97070.0 | 4.6281 | 167.79 | VALID_CROSSOVER |
| T4_125rec | 125 | 113.04 | json_vs_messagepack | 6306.0 | -1.7113 | nan | DOMINANT_B (smaller & faster CPU) |
| T4_125rec | 125 | 113.04 | messagepack_vs_json_gzip | 90764.0 | 6.3395 | 114.54 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_vs_json_gzip | 197996.0 | 6.189 | 255.93 | VALID_CROSSOVER |
| T5_250rec | 250 | 228.08 | json_vs_messagepack | 12625.0 | -4.2862 | nan | DOMINANT_B (smaller & faster CPU) |
| T5_250rec | 250 | 228.08 | messagepack_vs_json_gzip | 185371.0 | 10.4753 | 141.57 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_vs_json_gzip | 400058.0 | 12.4309 | 257.46 | VALID_CROSSOVER |
| T6_500rec | 500 | 458.59 | json_vs_messagepack | 25264.0 | -11.9084 | nan | DOMINANT_B (smaller & faster CPU) |
| T6_500rec | 500 | 458.59 | messagepack_vs_json_gzip | 374794.0 | 24.3392 | 123.19 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_vs_json_gzip | 1605815.0 | 182.7216 | 70.31 | VALID_CROSSOVER |
| T7_2000rec | 2000 | 1834.37 | json_vs_messagepack | 101062.0 | -29.1248 | nan | DOMINANT_B (smaller & faster CPU) |
| T7_2000rec | 2000 | 1834.37 | messagepack_vs_json_gzip | 1504753.0 | 211.8464 | 56.82 | VALID_CROSSOVER |
