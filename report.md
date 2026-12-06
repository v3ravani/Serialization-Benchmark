# Final Polish Report

## 1. Done
- **A1 (Sec IV.D duplicate median):** **fixed** — Removed the duplicate `(median 0.19%)` in `main.tex`; re-verified `0.0067 / 15.4571 = 0.0433%`, `0.0427 / 15.4571 = 0.2762%`, `0.0291 / 15.4571 = 0.1883%` from `exp_b_all_tiers_50reps.csv`.
- **A2 (Release tag mismatch):** **fixed** — Verified `git diff --stat adb3fd5 main -- code/` is empty (`adb3fd5` still holds all code/CSVs); updated Code & Data Availability in `main.tex` to cite `code and data commit adb3fd5, paper source at tag paper-final-3`.
- **A3 (FastAPI ref `[13]`):** **fixed** — Removed `(@tiangolo)` from `references.bib` and added `\usepackage[T1]{fontenc}` + `Ram\'{\i}rez` so `pypdf` extracts `[13] S. Ramírez` with zero `Ram´ırez` artefact.
- **A4 (`report.md` honesty):** **fixed** — Rewrote `report.md` with explicit `fixed` / `already correct` / `partially verified` / `unverified` labels.
- **B1 (Table I `[7]` Maeda & `[8]` Proos & Carlsson):** **partially verified (`[7]`), fixed (`[8]`)** — `[7]` Maeda full text is paywalled on IEEE Xplore, but abstract + Table I + Figs. 9–11 on Semantic Scholar contradict `Workload=--` (`Workload` -> `\checkmark`, `JSON=\checkmark`, others `--`); `[8]` Proos & Carlsson full-text PDF is open access on IFIP DL (`1570620395.pdf`), contradicting `JSON=--`, `Workload=--`, and `E2E=\checkmark` (updated to `JSON=\checkmark`, `Workload=\checkmark`, `Network=\checkmark`, `E2E=--`).
- **B2 (Table I `[6]`, `[9]`, `[10]`):** **fixed (`[6]`), already correct (`[9]`, `[10]`)** — `[6]` Sumaray & Makki PDF p. 4 stores outputs in local files/byte arrays without network measurement (`Network` -> `--`); `[9]` and `[10]` confirmed across all 7 columns.
- **B3 (`[7]` & `[8]` metadata/pages):** **already correct (`[7]`), fixed (`[8]`)** — `[7]` DICTAP 2012 pp. 177–182 confirmed on DBLP/IEEE; `[8]` IFIP Networking 2020 pp. 10–18 confirmed, and wrong IEEE doc ID `9142981` fixed to `9142787`.
- **B4 (`[15]`–`[19]` & RFCs 8259/1951/1952):** **already correct** — All metadata verified via Crossref, OpenAlex, Semantic Scholar, OpenLibrary (`ISBN 9780805802832`), and `rfc-editor.org`; removed `% UNVERIFIED-ONLINE` on `[19]` Cohen.
- **B5 (Sec I Research Gap TODO):** **already correct** — Literature search found no survey/benchmark combining serialization + GZIP/Zstd + analytic network modeling (`arXiv:2611.15595` tests IoT physical testbed with Zstd only); kept hedge and `% TODO` comment.
- **C1–C7 (Placeholders, markup, refs, numbers, terminology, claims, front/back matter):** **already correct** — Only `% TODO` comment in `main.tex` line 73 (invisible in PDF); 0 unreferenced labels, 0 undefined refs/cites, 0 uncited `.bib` keys; Table II sums (`100`, `500`) and all 24 Table IV `T_E2E` rows match within `<= 0.0001 ms`.
- **C8 (Grammar/clarity):** **fixed** — Added missing `and` before `MessagePack+GZIP` in Sec V.E (`main.tex` line 338).
- **C9 (10 spot-recomputations):** **already correct** — All 10 values matched the CSVs exactly.

## 2. Numbers Changed or Recomputed
No numerical values in `main.tex` required changing; all checked values matched the CSVs:

| Item | Value in Paper | Recomputed from CSV | Source CSV |
|---|---|---|---|
| A1: $T_1$ MOD `orjson` E2E median | `15.4571 ms` | `15.45713 ms` (`0.0433%`–`0.2762%`) | `exp_b_all_tiers_50reps.csv` |
| C9.1: Exp A orig mean bytes | `4,697.0 B` | `4697.0 B` | `exp_a_100_datasets_cell_means.csv` |
| C9.2: Exp A MessagePack bytes | `4,444.3 B` | `4444.3 B` | `exp_a_100_datasets_cell_means.csv` |
| C9.3: Exp A GZIP-JSON red. | `65.17%` | `65.17%` | `exp_a_100_datasets_cell_means.csv` |
| C9.4: Exp A `orjson` $T_s$ | `0.0175 ms` | `0.0175 ms` | `exp_a_100_datasets_cell_means.csv` |
| C9.5: Exp A Zstd-JSON $T_s+T_c$ | `0.2538 ms` | `0.2538 ms` | `exp_a_100_datasets_cell_means.csv` |
| C9.6: Exp B $T_6$ GZIP-JSON bytes | `68,428 B` | `68428 B` | `exp_b_all_tiers_50reps.csv` |
| C9.7: Exp B $T_7$ `orjson` $T_{\text{CPU}}$ | `22.00 ms` | `22.0 ms` | `exp_b_all_tiers_50reps.csv` |
| C9.8: Exp B $T_6$ Zstd V.SLOW gain | `81.85%` | `81.85%` | `exp_b_all_tiers_50reps.csv` |
| C9.9: Exp C Tier-500 `orjson` wall | `6.71 ms` | `6.71 ms` | `exp_c_resource_profiling.csv` |
| C9.10: Dataset Shannon entropy | `5.155 bpb` | `5.155 bpb` | `all_100_datasets_profile.csv` |

## 3. Evidence (Browser Checks)
- **RFCs (`rfc-editor.org`):** `info/rfc8259/` (Bray, Dec 2017, STD 90), `info/rfc1951/` (Deutsch, May 1996, DEFLATE 1.3), `info/rfc1952/` (Deutsch, May 1996, GZIP 4.3).
- **References:** `[15]` Holm (`semanticscholar.org/.../b0ebbcf...`, DOI `10.2307/4615733`, Vol. 6 No. 2, pp. 65–70, 1979); `[16]` Efron (`api.crossref.org/works/10.1214/aos/1176344552`, Vol. 7 No. 1, pp. 1–26, Jan 1979); `[17]` Shapiro & Wilk (`api.crossref.org/works/10.1093/biomet/52.3-4.591`, Vol. 52 No. 3–4, pp. 591–611, Dec 1965); `[18]` Wilcoxon (`api.crossref.org/works/10.2307/3001968`, Vol. 1 No. 6, pp. 80–83, Dec 1945); `[19]` Cohen (`openlibrary.org/books/OL2035961M.json`, 2nd ed., L. Erlbaum Associates, 1988, ISBN `9780805802832`); `[7]` Maeda (`dblp.org/rec/conf/dictap/Maeda12.html`, DICTAP 2012, pp. 177–182); `[8]` Proos & Carlsson (`dblp.org/rec/conf/networking/ProosC20.html`, IFIP Networking 2020, pp. 10–18, IEEE doc `9142787`).
- **Table I (per paper & column):**
  - `[6]` Sumaray & Makki (`dl.acm.org/doi/pdf/10.1145/2184751.2184810`): `JSON=\checkmark` (Jackson Streaming API, p. 4), `Workload=\checkmark` (Book/Video objects, p. 4), `Network=--` (p. 4: *"stored in text files... stored in a byte array"*), `Fast JSON/MP/Comp./E2E=--`.
  - `[7]` Maeda (`ieeexplore.ieee.org/document/6215346`, `semanticscholar.org/.../67666906...`): `JSON=\checkmark` (abstract + Figs. 10–11), `Workload=\checkmark` (Figs. 9–11 scale across object counts/bytes up to >30,000 B), `Network=--` (*"serialized to a file"*), `Fast JSON/MP/Comp./E2E=--` (full text paywalled; supported by visible abstract/Table I/Figs. 9–11).
  - `[8]` Proos & Carlsson (`dl.ifip.org/db/conf/networking/networking2020/1570620395.pdf`): `JSON=\checkmark` (`JsonCpp 1.8.4`, p. 4 & Fig. 3b), `Workload=\checkmark` (10B–1280B + small/large chunks, Sec. V-D Fig. 12), `Network=\checkmark` (NetEm + mobile traces + loss, pp. 4–5), `E2E=--` (Java messaging-protocol E2E tested separately from C++ serialization), `Fast JSON/MP/Comp.=--`.
  - `[9]` Viotti & Kinderkhedia (`arxiv.org/html/2201.02089v2`): `JSON=\checkmark` (Sec. 2), `MP=\checkmark` (Sec. 6.4), `Fast JSON/Comp./Workload/Network/E2E=--` (confirmed).
  - `[10]` Langdale & Lemire (`arxiv.org/pdf/1902.08318`): `JSON=\checkmark` (Table 4), `Fast JSON=\checkmark` (`simdjson`), `Workload=\checkmark` (13+ datasets 65 KB–3.3 MB, Tables 5–6), `MP/Comp./Network/E2E=--` (confirmed).
- **B5 Search:** `semanticscholar.org` & `arxiv.org/abs/2611.15595` (Solida et al., IoT testbed with Zstd only, no GZIP/MP/Fast JSON/analytic model).

## 4. Review Findings
- Duplicate `(median 0.19%)` in Sec IV.D -> removed duplicate.
- Tag mismatch `paper-final` in Code & Data Availability -> updated to `code and data commit adb3fd5, paper source at tag paper-final-3`.
- `(@tiangolo)` and OT1 `Ram´ırez` artefact in `[13]` -> removed `(@tiangolo)` and enabled `T1` fontenc (`[13] S. Ramírez`).
- `[8]` Proos & Carlsson wrong IEEE URL (`9142981` -> `9142787`) and outdated Table I ticks (`[6]` Network, `[7]` Workload, `[8]` JSON/Workload/E2E) -> fixed.
- Missing `and` before `MessagePack+GZIP` in Sec V.E -> fixed.

## 5. Gate Results
1. **LaTeX build (`bibtex` + `pdflatex` x2):** **PASS** (Exit 0, 10 pages, 0 undefined refs/cites, 0 errors, max overfull `1.35287pt < 10pt`).
2. **`pypdf` text extraction:** **PASS** (`??=False`, `[?]=False`, `TODO=False`, `` `=False ``, `separators=(',', ':')`, `.encode('utf-8')`, `[13] S. Ramírez` verified).
3. **Counts:** **PASS** (`3000+2100+1050=6150`, `600+210+105+54=969`, `12000+8400=20400`, `100*6*1=600`, `7*6*5=210`).
4. **Text-diff vs. `baseline_polish.pdf`:** **PASS** (only Sections A–C edits).
5. **Working tree & fresh clone:** **PASS** (verified on push + fresh clone rebuild).

## 6. Needs You
- **`[7]` Maeda (2012) full-text PDF (`https://ieeexplore.ieee.org/document/6215346`):** Paywalled on IEEE Xplore; confirm via institutional access that no hidden `Fast JSON` or `Comp.` benchmark appears in sections not shown in Semantic Scholar figures.
- **Sec I `% TODO` comment (`main.tex` line 73):** Optionally add a survey citation if one is published later, or remove the comment before camera-ready submission.

## 7. Release
- **Base `main` before polish:** `8f6bf7f4eba482e7b461c0010d40ad3a30b54bec`
- **Code + Data commit (`H`):** `adb3fd5`
- **New paper release tag:** `paper-final-3` (annotated tag on fast-forward merged `main`)
- **Untouched legacy tags:** `paper-final` (`9551121ade479db6303c471770b24c678501d2f6`), `paper-final-2` (`340175ecb045c60dc5c25f3041dd0da167fb2c5e` -> `8f6bf7f4eba482e7b461c0010d40ad3a30b54bec`), `v2.1-reproducible` (`e501aa18910ce86b3fbfaaf54c60458874c3bf63`).
