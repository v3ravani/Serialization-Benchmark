# Final Submission Report

## 1. Done
- **Task 1a (`[8]` Proos & Carlsson prose vs. Table I):** **fixed** — Added emulated network conditions (NetEm, mobile traces, packet loss) and varying message sizes clause.
- **Task 1b (`[7]` Maeda prose vs. Table I):** **fixed** — Added varying object counts and payload sizes clause; kept `"twelve"` unchanged.
- **Task 1c (`[6]` Sumaray & Makki, `[10]` Langdale & Lemire):** **already correct** — Checked both sentences; neither contradicts its Table I ticks (`[6]` no Network tick, `[10]` Workload tick).
- **Task 1d (Research Gap):** **already correct** — Verified gap claim applies only to the full combination; kept `"To our knowledge"` and hidden `% TODO` intact.
- **Task 1e (Table I ticks/caption):** **already correct** — Untouched.
- **Task 2.1–2.4 (Rebuild, `pypdf`, 10-page PNG visual inspection, text-diff):** **fixed** — Rebuilt cleanly to 10 pages; all visual and text checks passed.
- **Task 3.1–3.6 (`paper-final-4` tag, `adb3fd5` check, push, public repo, secrets, fresh clone):** **fixed** — Verified `code/` unchanged since `adb3fd5`, tagged `paper-final-4`, pushed `main` & tag, confirmed public repo & fresh-clone PDF match.
- **Task 4 (Decisions):** **fixed** — Documented in Section 5 below.

## 2. Edits Made
1. **Sec II.B (`[7]` Maeda, `main.tex` line 104):**
   - *Old:* `Maeda~\cite{maeda2012performance} benchmarked twelve XML, JSON, and binary libraries on a single host, concluding that no single library excels universally.`
   - *New:* `Maeda~\cite{maeda2012performance} benchmarked twelve XML, JSON, and binary libraries on a single host across varying object counts and payload sizes, concluding that no single library excels universally.`
2. **Sec II.B (`[8]` Proos & Carlsson, `main.tex` line 104):**
   - *Old:* `Proos and Carlsson~\cite{proos2020performance} evaluated CoAP, MQTT, AMQP, Protobuf, and FlatBuffers for vehicular digital twins, highlighting serialization vs.\ transfer trade-offs.`
   - *New:* `Proos and Carlsson~\cite{proos2020performance} evaluated CoAP, MQTT, AMQP, Protobuf, and FlatBuffers for vehicular digital twins under emulated network conditions (NetEm, mobile traces, and packet loss) and varying message sizes, highlighting serialization vs.\ transfer trade-offs.`
3. **Code and Data Availability (`main.tex` line 435):**
   - *Old:* `(\url{https://github.com/v3ravani/Serialization-Benchmark}, code and data commit \texttt{adb3fd5}, paper source at tag \texttt{paper-final-3})`
   - *New:* `(\url{https://github.com/v3ravani/Serialization-Benchmark}, code and data commit \texttt{adb3fd5}, paper source at tag \texttt{paper-final-4})`

## 3. Checks
- **Build & `pypdf`:** 10 pages, exit code `0`, 0 undefined refs/citations, `??=False`, `[?]=False`, `TODO=False`, backticks=`False`, `separators=(',', ':')`, `.encode('utf-8')`, `[13] S. Ramírez` clean, page 1 shows title, `Prithvi Kharje`, `Viraj Ravani`, and `{prithvi.kharje, viraj.ravani}@somaiya.edu`.
- **Text-diff vs. `baseline_submit.pdf`:** Only the Task 1 clauses, `paper-final-3` -> `paper-final-4`, and standard LaTeX float repositioning across pages.
- **Page-by-page PNG inspection (`pdftoppm -png -r 80`):**
  - **Page 1:** Title, both authors, `somaiya.edu` email, Abstract, Index Terms, Sec I intro; no overlap/clipping.
  - **Page 2:** RQs, Hypotheses, Sec II.A–B, Table I at top right; crisp and balanced.
  - **Page 3:** Fig. 1, Table II, Sec III, Sec IV.A–C; clean layout.
  - **Page 4:** Table III, Eqs. (1)–(4), Sec IV.D, Sec V start; all equations and borders intact.
  - **Page 5:** Fig. 2, Fig. 3, Fig. 4, Sec V.A–B; readable legends and axes.
  - **Page 6:** Fig. 5, Fig. 6, Sec V.C–D; no overlapping labels.
  - **Page 7:** Full-width Table IV at top, Sec V.D–E; all 24 rows clear.
  - **Page 8:** Fig. 7, Table V, Fig. 8, Fig. 9, Sec VI start; all cells and plots crisp.
  - **Page 9:** Full-width Table VI at top, RQ7, Hypothesis Evaluation, Practical Implications, Threats to Validity; clean.
  - **Page 10:** Threats (cont.), Sec VII Conclusion, Code & Data Availability (`paper-final-4`), balanced References `[1]`–`[19]`; no orphan lines.

## 4. Tag and Repo
- **Paper release commit (`main` & `paper-final-4`):** `1fdb6d58b6d85bc4bce441b8bb1a387e0726489d` (tag object `e67b41dd7390a4e810bc08c697eade2c1b0230a5`; `origin/main` matched at tag time; `report.md` committed right after on `main`).
- **`git ls-remote --tags origin`:**
  - `9551121ade479db6303c471770b24c678501d2f6 refs/tags/paper-final` -> `5d9abd9db89774b03ca758abddc226df40703163` (untouched)
  - `340175ecb045c60dc5c25f3041dd0da167fb2c5e refs/tags/paper-final-2` -> `8f6bf7f4eba482e7b461c0010d40ad3a30b54bec` (untouched)
  - `cfa4d4b8058649f794d5b8c17d3edaf4e1821936 refs/tags/paper-final-3` -> `557bb0709ffb7b197ff7695435bf1e3d170547ad` (untouched)
  - `e67b41dd7390a4e810bc08c697eade2c1b0230a5 refs/tags/paper-final-4` -> `1fdb6d58b6d85bc4bce441b8bb1a387e0726489d` (new)
  - `e501aa18910ce86b3fbfaaf54c60458874c3bf63 refs/tags/v2.1-reproducible` -> `7a111109e22f06e59f8b214b8ddaa583a5d91edb` (untouched)
- **Public repo:** **Yes** — `https://api.github.com/repos/v3ravani/Serialization-Benchmark` returned `private=False, visibility=public`, showing `final_paper.pdf`, `main.tex`, and `code/results/tables` (17 CSVs).
- **Secrets scan (`git grep -I -n -E "api[_-]?key|secret|token|password"`):** **Clean** — 46 benign matches only (`tokenization`, `token-bucket`, `tokens`); zero credentials or personal data.
- **Fresh-clone (`paper-final-4`):** Built cleanly (`pdflatex` exit `0`, 10 pages, `Exact text match: True`, `??=False`, `[?]=False`).

## 5. Decisions
- **`[7]` Maeda `Workload` tick:** Kept; basis = abstract, Table I, and Figs. 9–11 on Semantic Scholar; full text paywalled; status `"partially verified"`.
- **`[8]` `E2E` tick (`--`):** Kept; reason = messaging-protocol E2E tested separately from C++ serialization; one-cell change if a reviewer disagrees.
- **`"To our knowledge, prior evaluations rarely combine ..."`:** Hedge kept, uncited.
- **Hidden `% TODO` comment (line ~73):** Left in place; harmless and invisible in PDF.

## 6. Needs You
- **`[7]` Maeda (2012) full-text PDF (`https://ieeexplore.ieee.org/document/6215346`):** Paywalled on IEEE Xplore if you wish to inspect the full PDF via institutional login.
