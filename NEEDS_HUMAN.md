# Items Requiring Human Verification (`NEEDS_HUMAN.md`)

1. **Level-Sweep Interleaved Rerun (`code/scripts/rerun_level_sweep.py`):**
   - The 50-repetition sweep in the paper was run separately from the main Exp B scaling tables and showed an uninvestigated Zstd level-1 anomaly (`36.17 ms` vs. `24.49 ms` at level 3 on $T_6$) and GZIP level-9 size increase (`+473 B` over level 6). Run `python code/scripts/rerun_level_sweep.py` if you wish to regenerate interleaved timings in the same process.

2. **Experiment A Pinning Decision:**
   - Experiment A ran unpinned at normal priority in `run_full_experiments.py` (whereas Exp B and Exp C used core-0 affinity and `HIGH_PRIORITY_CLASS`). The paper now explicitly discloses this limitation for sub-20 $\mu$s timings; decide if you want to rerun Exp A pinned.

3. **Table I Source Verification (`[6]`–`[10]`):**
   - Author-read PDFs for references `[6]`–`[10]` were not available locally. Please verify every checkmark in Table I against the source papers—especially **Viotti & Kinderkhedia (`[9]`)** `Comp.` and `Workload` columns, and **Sumaray & Makki (`[6]`)** `Network` column.

4. **Bibliography Metadata Verification (`references.bib`):**
   - **New entries tagged `% UNVERIFIED-ONLINE`:** Confirm exact edition/publisher/URL/title for `cohen1988statistical` (Cohen 1988, 2nd ed., Lawrence Erlbaum Associates), `pep784` (`https://peps.python.org/pep-0784/`), and `fastapi_docs` (`https://fastapi.tiangolo.com/`).
   - **Existing entries:** Confirm RFC 8878 relationship note (`Obsoletes RFC 8478; updated by RFC 9659`) on `[5]`, and page numbers / DOIs on `[6]` (`48:1--48:6`), `[7]` (`177--182`), `[8]` (`10--18`), and `[9]` (`arXiv:2201.02089`).
   - **Section I Research Gap (`% TODO` comment):** Add a peer-reviewed survey or systematic-review citation supporting `"To our knowledge, prior evaluations rarely combine..."` if available, or retain the hedge.

5. **Upstream Package Version Verification (PyPI / python.org):**
   - Verified locally that `code/requirements.txt`, `code/results/environment.txt`, local `pip freeze`, and **Table III** agree 100%. Manually verify upstream release availability for your target venue/environment:
     - `Python 3.14.6` (`python.org`)
     - `orjson 3.13.0`, `msgpack 1.2.2`, `numpy 2.5.1`, `scipy 1.18.1`, `fastapi 0.139.0`, `psutil 7.2.2` (`pypi.org`)

6. **Laptop Power Plan / Thermal State:**
   - `code/results/environment.txt` does not record Windows power plan (AC plugged-in vs. battery, High Performance vs. Balanced) or CPU boost/thermal throttling state for the `AMD Ryzen 5 5500U` host. Record and update Threats (1) if known.
