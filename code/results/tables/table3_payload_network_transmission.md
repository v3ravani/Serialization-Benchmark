# Table 3: Payload and Network Transmission Benchmark

| Format      | Profile   |   Original Size (B) |   Payload Size (B) |   Reduction (%) |   T_net Mean (ms) |   T_net P95 (ms) |
|:------------|:----------|--------------------:|-------------------:|----------------:|------------------:|-----------------:|
| json        | SLOW      |               10245 |              10245 |            0    |           50.6007 |          50.6007 |
| json_gzip   | SLOW      |               10245 |               3851 |           62.41 |           50.2082 |          50.2082 |
| messagepack | SLOW      |               10245 |               8597 |           16.09 |           50.7257 |          50.7257 |
