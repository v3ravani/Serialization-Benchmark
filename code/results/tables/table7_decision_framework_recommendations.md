# Table 7: Final Decision Framework Results & Recommendations

| Format      | Decision Zone   | Regime    |   Relative Gain (%) |   Net Time Saved (ms) |   CPU Overhead (ms) | Recommendation                                          |
|:------------|:----------------|:----------|--------------------:|----------------------:|--------------------:|:--------------------------------------------------------|
| json_gzip   | NO_SWITCH       | CPU_BOUND |               -8.81 |                 0.393 |               5.006 | Stay with JSON. 'json_gzip' offers <5% gain (-8.81%).   |
| messagepack | NO_SWITCH       | BALANCED  |               -0.61 |                -0.125 |               0.192 | Stay with JSON. 'messagepack' offers <5% gain (-0.61%). |
