# Table 2: Experimental Variables and Network Profiles

| Category | Variable | Values |
| --- | --- | --- |
| Serialization | Format | json, json_gzip, messagepack, messagepack_gzip, json_orjson, json_zstd |
| Workload | 100 Individual Datasets | batch_001..batch_100 (5 records each, 3,842 - 6,262 B) |
| Workload | Scaling Tiers | 7 tiers: 5 to 2,000 records (4.26 KiB - 1,834.37 KiB) |
| Workload | Structure | Nested JSON (depth=4, 14 top-level fields, mixed types) |
| Network | FAST | 1000.0 Mbps bandwidth, 1.0 ms one-way latency, 0% loss |
| Network | MODERATE | 100.0 Mbps bandwidth, 15.0 ms one-way latency, 0% loss |
| Network | SLOW | 10.0 Mbps bandwidth, 50.0 ms one-way latency, 0% loss |
| Network | VERY_SLOW | 1.0 Mbps bandwidth, 150.0 ms one-way latency, 0% loss |
| Runtime | Repetitions / Warmup | Exp A: 5 (+1); Exp B T1-T7: 50 (+5, pinned); Sweep: 50 (+5, pinned); Exp C: 200/50/30 loops (+3) |
