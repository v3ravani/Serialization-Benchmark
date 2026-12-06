# Table 3: Experimental Matrix Summary

| Experiment | Formats | Datasets / Tiers | Networks | Measured Reps | Measured Units | Warmups Excluded | Modelled Evaluations |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: |
| Exp A: 100-Dataset Matrix | 6 | 100 | 4 | 5 | 3,000 format runs | 600 | 12,000 |
| Exp A2: HTTP `/data` Verification | 6 | 100 | 1 | 1 | 600 HTTP checks | 0 | 0 |
| Exp B: Unified Scaling ($T_1$--$T_7$) | 6 | 7 | 4 | 50 | 2,100 format runs | 210 | 8,400 |
| Exp B-Sweep: GZIP/Zstd Levels | 7 | 3 | 1 | 50 | 1,050 format runs | 105 | 0 |
| Exp C: CPU & Memory Profiling | 6 | 3 | 1 | 200/50/30 loops | 1,680 loops (18 cells) | 54 | 0 |
