# Table 2: Experimental Variables and Network Profiles

| Category | Variable | Values |
| --- | --- | --- |
| Serialization | Format | json, json_gzip (level=6), messagepack |
| Workload | 100 Individual Datasets | batch_001..batch_100 (5 records each, 3,842 - 6,262 B) |
| Workload | Scaling Tiers | 7 tiers: 5 to 2,000 records (4.59 KB - 1,834.76 KB) |
| Workload | Structure | Nested JSON (depth=4, 14 top-level fields, mixed types) |
| Network | FAST | 1000.0 Mbps bandwidth, 1.0 ms one-way latency, 0% loss |
| Network | MODERATE | 100.0 Mbps bandwidth, 15.0 ms one-way latency, 0% loss |
| Network | SLOW | 10.0 Mbps bandwidth, 50.0 ms one-way latency, 0% loss |
| Network | VERY_SLOW | 1.0 Mbps bandwidth, 150.0 ms one-way latency, 0% loss |
| Runtime | Repetitions / Warmup | 5 measured repetitions + 1 warmup per cell |
