# Final Cleanup Report

## 1. Done
- **Section A (`e593e8b`, `final-cleanup`):**
  - **A1:** Removed the duplicate `(deserialization heap was 13.25 KiB)` in Section V.D.
  - **A2:** Reworded $T_1$ MODERATE in Section IV.D from `"falls within the \pm 0.2\% band"` to `"falls largely within the \pm 0.2\% band (median 0.19\%)"` after recomputing from CSV.
  - **A3:** Replaced curly quotes in `separators=(',', ':')` and `.encode('utf-8')` in Section II.A with `\textquotesingle{}` inside `\texttt{...}`. Verified straight ASCII `'` in `pypdf` extracted text.
  - **A4:** Standardized the $T_6$ stdlib JSON vs. GZIP-JSON break-even to **`448.12 Mbps`** across Sections IV.C and V.D, keeping `448.11 Mbps` (from rounded `7.162 ms`) only in the Section IV.C rounding note.
- **Section B (verified; no `main.tex` edits required):**
  - Recomputed all 10 paired Cohen's $d$ and raw two-sided Wilcoxon $p$-values from `code/results/exp_a_100_datasets_cell_means.csv` ($n=100$). Confirmed `MessagePack Td (+0.68)` and `Zstd Deser (-0.68)` are an exact numerical coincidence, and `p <= 1.79e-11` is the true maximum across all 10 comparisons.
- **Section C (verified):**
  - **C1:** Confirmed `adb3fd5` and `paper-final` (`9551121`) on `origin`. No code or CSV files were modified (`H = adb3fd5` remains valid); new tag `paper-final-2` marks the final paper release.
  - **C2:** Verified `code/scripts/run_full_experiments.py` lines `560–569` (`tracemalloc.start()`/`stop()`) vs. `576–580` (timed loops): `tracemalloc` is disabled during timed loops.
  - **C3:** Verified `code/results/overlap_sensitivity_analysis.csv`: plain argmin yields `8/28` streaming (`7/24` excl. $T_7$) and `7/28` sender (`6/24` excl. $T_7$); Table V reports `4/28` streaming and `4/28` sender (`3/24` excl. $T_7$).
  - **C4:** Browser-verified all 7 software versions exist upstream (HTTP 200); no text edits needed.
- **Section D (`db00c5a`, `final-cleanup`):**
  - **D1–D4:** Verified RFCs, PEP 784 (`Emma Harper Smith`, `2025`), FastAPI homepage (`@tiangolo` / `Sebastián Ramírez`), Sumaray & Makki (`48:1--48:6`, `"bandwidth limited"`), Viotti & Kinderkhedia (arXiv `2201.02089v2`, JSON/MessagePack only, no compression/workload evaluation), Langdale & Lemire (`941–960`), and Georges et al. (`57–76`). Updated `pep784` and `fastapi_docs` in `research-paper/final_research_paper/references.bib`.

---

## 2. Numbers Changed & Recomputed

### Section A Recomputations
- **A2 ($T_1$ MODERATE relative band):** `0.0067 / 15.4571 = 0.0433%` (`0.04%`), `0.0427 / 15.4571 = 0.2762%` (`0.28%`), `0.0291 / 15.4571 = 0.1883%` (`0.19%`).
- **A4 ($T_6$ JSON vs. GZIP-JSON break-even):** `S_A = 469,599 B`, `S_B = 68,428 B`, `T_CPU,A = 21.1653 ms`, `T_CPU,B = 28.3272 ms` -> `(401,171 * 8) / (7.1619 * 1000) = 448.1173 Mbps -> 448.12 Mbps` (vs. `448.11 Mbps` using rounded `7.162 ms`).

### Section B Recomputations (`exp_a_100_datasets_cell_means.csv`, $n = 100$, $d = \text{mean}(\text{JSON} - \text{format}) / \text{SD}(\text{JSON} - \text{format})$)
| Comparison | Metric | Cohen's $d$ (exact / paper) | Raw Wilcoxon $p$ |
|---|---|---:|---:|
| stdlib JSON vs. `orjson` | $T_s$ | `+2.0397` (`+2.04`) | `4.0162e-18` |
| stdlib JSON vs. `orjson` | $T_d$ | `+1.7032` (`+1.70`) | `9.0439e-18` |
| stdlib JSON vs. MessagePack | $T_s$ | `+1.5153` (`+1.52`) | `6.1661e-17` |
| stdlib JSON vs. MessagePack | $T_d$ | `+0.6785` (`+0.68`) | `4.4054e-15` |
| stdlib JSON vs. GZIP-JSON | $T_s+T_c$ | `-1.6317` (`-1.63`) | `1.6983e-16` |
| stdlib JSON vs. GZIP-JSON | $T_{dc}+T_d$ | `-1.2421` (`-1.24`) | `2.2625e-16` |
| stdlib JSON vs. Zstd-JSON | $T_s+T_c$ | `-0.7358` (`-0.74`) | `1.5583e-13` |
| stdlib JSON vs. Zstd-JSON | $T_{dc}+T_d$ | `-0.6824` (`-0.68`) | `3.9137e-12` |
| stdlib JSON vs. MessagePack+GZIP | $T_s+T_c$ | `-1.0112` (`-1.01`) | `4.1166e-16` |
| stdlib JSON vs. MessagePack+GZIP | $T_{dc}+T_d$ | `-0.2207` (`-0.22`) | `1.7934e-11` |

---

## 3. Browser Evidence
- `https://www.python.org/downloads/release/python-3146/` -> Python 3.14.6 exists (released June 10, 2026).
- `https://pypi.org/project/msgpack/1.2.2/` -> HTTP 200, `msgpack 1.2.2`.
- `https://pypi.org/project/orjson/3.13.0/` -> HTTP 200, `orjson 3.13.0`.
- `https://pypi.org/project/fastapi/0.139.0/` -> HTTP 200, `fastapi 0.139.0`.
- `https://pypi.org/project/numpy/2.5.1/` -> HTTP 200, `numpy 2.5.1`.
- `https://pypi.org/project/scipy/1.18.1/` -> HTTP 200, `scipy 1.18.1`.
- `https://pypi.org/project/psutil/7.2.2/` -> HTTP 200, `psutil 7.2.2`.
- `https://www.rfc-editor.org/info/rfc8878/` -> Obsoletes RFC 8478; Updated by RFC 9659.
- `https://peps.python.org/pep-0784/` -> Author `Emma Harper Smith`, `2025`, `Final`.
- `https://fastapi.tiangolo.com/` -> Homepage links `@tiangolo` (`Sebastián Ramírez`).
- `https://doi.org/10.1145/2184751.2184810` -> Sumaray & Makki, `Article No.: 48, Pages 1 - 6`, abstract notes `"bandwidth limited"`.
- `https://arxiv.org/abs/2201.02089` & `https://arxiv.org/html/2201.02089v2` -> Viotti & Kinderkhedia, arXiv preprint; JSON and MessagePack only, no compression or workload-size evaluation.

---

## 4. Verification Gate
1. **LaTeX build (`pdflatex` + `bibtex` + `pdflatex` x2):** Exit code `0`, 10 pages, 0 undefined references/citations, 0 errors.
2. **PDF text check (`pypdf`):** `??` = `False`, `[?]` = `False`.
3. **Straight ASCII quotes & accent check:** `separators=(',', ':')` and `.encode('utf-8')` render with straight `'`; `Ramírez` renders cleanly (`'Ram ´ırez, “FastAP'`).
4. **Cross-references:** Figs 1–9, Tables I–VI, and Eqs (1)–(4) all present and referenced.
5. **Markup hygiene:** No single backticks, `**`, `##`, or curly quotes inside `\texttt{...}`; only the D5 `% TODO` comment remains in `main.tex`.
6. **Arithmetic & baseline diff:** `3000 + 2100 + 1050 = 6150`, `600 + 210 + 105 + 54 = 969`, `12000 + 8400 = 20400`; `final_paper.pdf` vs. `baseline_cleanup.pdf` diff matches only Section A/D edits.
7. **Temp cleanup:** Removed `.aux`, `.bbl`, `.blg`, `.log`, `.out` artifacts.

---

## 5. Needs You
- **Paywalled IEEE full-text ticks (`[7]` Maeda, `[8]` Proos & Carlsson):** Full PDFs are behind IEEE Xplore paywalls; Table I ticks were left unchanged.
- **D5 survey citation (`% TODO` in `main.tex`):** Add a published survey/systematic-review citation if desired.
- **Cohen (1988) publisher page:** Confirm Routledge/Lawrence Erlbaum edition page numbers if required by venue style.
- **Laptop power plan & optional Zstd L1 / Exp A reruns:** Hardware power-plan state and any optional Zstd level 1 rerun require local execution on the original benchmark machine.

---

## 6. Release Metadata
- **Base `main` commit before cleanup:** `5d9abd9db89774b03ca758abddc226df40703163`
- **Code + Data commit (`H`):** `adb3fd5` (tag `paper-final` at `9551121ade479db6303c471770b24c678501d2f6`)
- **Paper release tag:** `paper-final-2` (fast-forward merge of `final-cleanup` into `main`)
