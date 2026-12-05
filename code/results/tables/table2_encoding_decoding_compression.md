# Table 2: Encoding, Decoding & Compression Benchmark

| Format      |   Samples |   T_ser Mean (ms) |   T_ser P95 (ms) |   T_deser Mean (ms) |   T_deser P95 (ms) |   T_comp Mean (ms) |   T_decomp Mean (ms) |   Total Proc CPU (ms) |
|:------------|----------:|------------------:|-----------------:|--------------------:|-------------------:|-------------------:|---------------------:|----------------------:|
| json        |         1 |            1.0776 |           1.0776 |              0.6739 |             0.6739 |                  0 |                    0 |                1.7515 |
| json_gzip   |         1 |            3.6253 |           3.6253 |              3.1324 |             3.1324 |                  0 |                    0 |                6.7577 |
| messagepack |         1 |            1.3717 |           1.3717 |              0.5718 |             0.5718 |                  0 |                    0 |                1.9435 |
