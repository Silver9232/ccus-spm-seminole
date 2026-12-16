# Open-Source Smart Proxy Modeling of CO₂ Foam SAG in an OPM Flow Field Model

Computational materials for manuscript **ECMX-D-26-00617 (Round 3)**. This workflow combines OPM Flow reservoir simulations, Python automation and machine-learning regression to predict cumulative oil production and operational gas retention for a field-derived CO₂ foam surfactant-alternating-gas (SAG) reservoir sector model.

**Status: partial reproduction, not a certified complete reproduction of the final R3 manuscript.** Original historical data, full-precision diagnostic replacements, generic simulation inputs, reconstructed analysis scripts and selected execution records are supplied. Some final experiment records remain unavailable; four checked numerical quantities differ from the reported results. No numerical simulations of the de-identified decks have been executed in this package preparation. See [release limitations](docs/RELEASE_CHECKLIST.md) before interpreting or publishing these materials.

## Repository contents

| Path | Contents |
|---|---|
| `data/historical/` | Eight byte-preserved CSV datasets; 50, 100, 200 and 300 observations per sampling design (Random and LHS), 1,300 observations in total. |
| `data/analysis/` | Analysis datasets with stable case IDs, diagnostic corrections, Z-scores and target statistics. All sampled inputs are preserved. |
| `data/diagnostics/` | Full-precision archived field-level diagnostic endpoint records, changes and historical nearest-neighbor observations. |
| `simulator/` | Generic parameterized OPM Flow deck, eight include files, four diagnostic examples, rendering and endpoint-extraction tools, archived comparison endpoints and static validation. |
| `src/` | Data preparation, reconstructed ML evaluation, generic simulation replay, metric verification, file verification and audit plotting. |
| `reference/` | Reported Tables 1–5 transcribed from the R3 manuscript, plus historical dataset provenance and hashes. These are reference values, not newly fitted results. |
| `validation/` | Reconstructed predictions, split IDs, fit logs, repetition metrics, summary metrics and agreement checks, including discrepancies. Archived field-level diagnostic reference checks are clearly labeled. |
| `tests/` | Automated integrity, data, split, metric and generic-input checks. |
| `docs/` | Data dictionary and release limitations. |
| `PaperIII_R3_Reproduction_Checks.ipynb` | Notebook for non-simulation verification and optional new calculations. |
| `MANIFEST.sha256.json` | SHA-256 inventory of the delivered files, excluding the inventory itself. |

Superseded notebooks, original identifying model files, well-name correspondence tables, original coordinate offsets, raw simulator archives and unsanitized logs are intentionally excluded. Historical datasets are retained because they are required to reproduce the investigation of anomalous observations in the paper. The full final Borehole benchmark and the remaining original final-R3 execution records have not been recovered; their absence is documented rather than filled with substitute results.

## 1. Data and physical scope

The three inputs are gas injection rate (600–1,500 Mscf/d), surfactant-solution injection rate (200–500 stb/d) and foam concentration (0.1–10 lb/Mscf). The two prediction targets are cumulative oil production (FOPT, stb) and cumulative gas retention (FGIT − FGPT, Mscf), evaluated at day 755, including the pre-SAG operating period. Gas retention is an operational gas balance, not evidence of permanent geological CO₂ storage. Exact standard reference conditions are not independently established from the CSV metadata.

Three historical LHS records are corrected using the archived full-precision day-755 diagnostic values for oil production, gas retention, gas injection and gas production. All other outputs and all 1,300 sampled input combinations remain unchanged. Stable IDs derive from the archived one-based row order. The two original dataset versions (historical and analysis) are necessary to assess the effect of flagged output treatment. See [data dictionary](docs/DATA_DICTIONARY.md).

The generic model retains the active reservoir parameters, relative geometry, grid indices, well completions, controls and operating schedule. Well identifiers and titles are generic; horizontal coordinates were translated to a local coordinate frame. The original ownership remains with the University of Bergen (UiB). The de-identification approach and permitted public redistribution scope must be confirmed with the model owner before publication. De-identification removes direct identifiers from the model files but does not guarantee that the field cannot be inferred from geometry, the associated publication or repository context.

## 2. Python environment

Python 3.13.5 and the versions in `requirements.txt` were used for the independent reconstruction checks (scikit-learn 1.8.0). These pins describe the reconstruction environment, not proof of the exact environment used for every original final R3 experiment. Differences in numerical libraries and platform can affect optimization-based learners.

Open a terminal in the repository root. On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/verify_release.py
.\.venv\Scripts\python.exe src/verify_opm.py
.\.venv\Scripts\python.exe src/verify_results.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On Linux or WSL, use Python 3.13.5 if available:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/verify_release.py
python src/verify_opm.py
python src/verify_results.py
python -m unittest discover -s tests -v
```

The verification commands are read-only (temporary rendered decks are deleted). The notebook can be opened with VS Code's Python and Jupyter extensions using the same environment. Generated results belong under the ignored `runs/` folder; do not overwrite reference or validation files. The manifest checks byte integrity and detects unexpected release files. `python src/verify_release.py --strict` intentionally exits unsuccessfully while the full-reproduction gate remains open.

## 3. Reconstruct the data

```bash
python src/prepare_data.py --out runs/prepared_data
```

This writes new analysis CSVs, flagged-record diagnostics, endpoint replacements and target statistics to a new directory, without modifying the released datasets. Compare the outputs with `data/analysis/`. The shipped analysis files are used by the evaluation scripts. Do not change case order, outputs or units to force agreement with reported metrics.

## 4. Reproduce reservoir simulation inputs and replay

All input decks required for the 1,300 historical input rows can be rendered from the generic model template and the archived input values. OPM Flow is installed separately, preferably in Linux or WSL; the archived diagnostic runs used 2026.04. See [simulator guide](simulator/README.md) for the file structure and run settings.

Static verification of all input combinations (no simulator execution):

```bash
python src/verify_opm.py --all-cases
```

Render a dataset or selected cases into a new local directory:

```bash
python simulator/render_cases.py --inputs data/historical/LHS_300.csv --design LHS --n 300 --out runs/rendered_LHS_300
```

Replay a prepared diagnostic example with the recorded 300-case diagnostic rank/thread configuration, using an MPI-enabled Flow installation:

```bash
python src/run_flow.py --flow flow --ranks 2 --threads 1 --cases LHS_300_279 --out runs/replay_300_279
```

Use `--flow /absolute/path/to/flow` if needed; the 200-case diagnostic examples used four MPI ranks. The runner captures execution parameters and completion, extracts day-755 endpoints and saves comparisons with archived reference values when available. `simulator/expected_endpoints.csv` contains four **pre-anonymization** diagnostic endpoint rows, not new simulation outputs. Review simulation completion, convergence, controls and endpoint differences before claiming equivalence. These commands have not been tested against a live Flow executable in the present package preparation; the static checks do not demonstrate numerical equivalence.

## 5. Reproduce the machine-learning analyses

The evaluation implementation is an independent reconstruction of the documented final R3 methods. Five partition seeds (7, 8, 10, 21, 42) and estimator seed 7 are used where appropriate. Each experiment has its own split and evaluation protocol. Learned transformations are fitted on the relevant training data only. Separate targets are fitted, and prediction errors are computed in original physical units. The pooled predictions within each repetition are used to calculate RMSE and R²; sample standard deviation is calculated across repetitions. Fixed common-reference assessments use five development refits on a fixed evaluation population. The reconstruction choices requiring final reconciliation are listed in the release limitations.

Run each command from repository root in the configured Python environment. In PowerShell, replace `python` with `.\.venv\Scripts\python.exe` if the environment is not activated. Each output directory must be new.

| Paper assessment | Command |
|---|---|
| Figure 5 — treatment of flagged outputs | `python src/evaluate.py --experiment flagged --out runs/flagged` |
| Figure 6a — independent dataset sizes | `python src/evaluate.py --experiment sizes --out runs/sizes` |
| Figure 6b — nested training subsets | `python src/evaluate.py --experiment nested --out runs/nested` |
| Figures 7–8 — repeated matched references | `python src/evaluate.py --experiment matched --out runs/matched` |
| Table 3 — fixed common references | `python src/evaluate.py --experiment fixed --out runs/fixed` |
| Figure 9 — stacking comparisons | `python src/evaluate.py --experiment stacking --out runs/stacking` |
| Figure 10 — MLP sensitivity | `python src/evaluate.py --experiment ofat --out runs/ofat` |
| Table 4 — component-wise hybrid tuning | `python src/evaluate.py --experiment tuning --out runs/tuning` |
| Table 5 — comparative learners | `python src/evaluate.py --experiment comparative --out runs/comparative` |
| Supplementary gas-balance assessment | `python src/evaluate.py --experiment gas_balance --out runs/gas_balance` |

For a quick independent baseline refit, run:

```bash
python src/evaluate.py --experiment comparative --models OLS Quadratic --out runs/baselines
```

For a plot from an available execution summary (an audit plot, not an exact copy of the published figure):

```bash
python src/plot_results.py --summaries validation/sizes_mlp/summary_metrics.csv --out runs/figure6_mlp
```

The evaluation script writes predictions, case assignments, fit logs, repetition metrics, summary metrics and environment metadata. Tuning also records candidate scores. The full GPR and hybrid search computations may be costly. The original final R3 scripts/partitions are not all available; the commands for unmatched assessments are proposed reconstructions, not verified exact reproductions. Do not substitute their outputs for reported manuscript values without reconciliation.

## 6. What has been verified

`validation/manuscript_comparison.csv` records 110 checked scalar quantities: 106 match at manuscript reporting precision; four differ (the MLP oil-production mean RMSE and repetition-level SD for each sampling design in Table 5). Table 3, the checked MLP independent-design means, OLS/quadratic/GBR/RF comparative results, MLP gas-retention metrics and the principal gas-balance quantities agree at reported precision. The saved numerical results and remaining discrepancies are retained. This count is **not** a measure of the percentage of the entire paper reproduced. Verification of archived predictions and aggregates is distinct from fresh model refitting. In the consolidated package preparation, a fresh OLS/full-quadratic comparative evaluation reproduced all eight saved mean-RMSE/sample-SD pairs exactly in the pinned environment. The data preparation and ten automated tests also passed. See `validation/package_checks.json`.

The public simulator input files and four example decks pass static integrity and rendering checks. The four archived diagnostic endpoints agree across the public reference tables. Original identifying binary summaries/logs are withheld and cannot be reread from this public package; the archived extraction results are included. All 1,300 case inputs can be generated without resampling. Live simulator execution, the other eight neighbor diagnostic records, the final Borehole benchmark, and the unrecovered original final-R3 experiments remain outstanding.

## 7. License and citation

The existing repository's GPL-3.0 license text is retained. This does not extend or establish permission to redistribute third-party or UiB-owned reservoir model data beyond the model owner's authorization. Cite manuscript ECMX-D-26-00617 using its final bibliographic details when available, together with the exact repository revision used. No DOI or final release tag is asserted here.
