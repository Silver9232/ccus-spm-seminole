# East Seminole CO₂ foam SAG — Paper III R3

**Manuscript:** ECMX-D-26-00617, *Open-Source Smart Proxy Modeling of CO₂ Foam SAG in an OPM Flow Field Model*.

**Release status: verified partial reproduction / release candidate, NOT a completed public R3 release.** This package combines recovered original data and simulator evidence with independently reconstructed analysis code. It must not be represented as the exact complete original R3 computational archive. See [release checklist](docs/RELEASE_CHECKLIST.md) and [numerical reconciliation](validation/manuscript_comparison.csv).

## What is included

| Directory | Contents and provenance |
|---|---|
| `data/historical/` | Eight byte-preserved historical CSVs (50, 100, 200, 300 cases each for Random and LHS; 1,300 observations total). All match the recovered older R3 archive. |
| `data/analysis/` | ID-bearing analysis copies; full-precision diagnostic replacement of all four outputs for three flagged LHS cases, correction audit, historical flags, target statistics. All sampled inputs retained. |
| `data/diagnostics/` | Original full-precision diagnostic endpoint and change records; original historical nearest-neighbor coordinates and endpoints. |
| `simulator/original_model/` | Recovered original `seminole.mako`, `datagen.py`, reservoir include files, and model-archive CSVs. The latter are not necessarily the manuscript's datasets. |
| `simulator/recovered/` | Four original rendered decks and the recorded OPM Flow 2026.04 binary summaries and logs for the three flagged cases and neighbor LHS_300_282. Original nested archives retained in `simulator/`. |
| `src/` | Portable data preparation, original-template rendering, binary-summary verification, simulation replay interface, independently reconstructed evaluation protocols, verification and plotting. |
| `reference/` | Five numbered tables copied from `ECMX-D-26-00617_R3_WithMarks(2).docx`, not fresh calculations. Original dataset source manifest and checksums. |
| `validation/` | Actual new predictions, split IDs, fit/warning logs, repetition metrics, summary metrics, checks against manuscript quantities and data-driven audit plots. |
| `docs/` | Source provenance, earlier recovered split-generation code for audit only, assumptions, release checklist. |
| `legacy/` | Earlier original notebooks, retained solely for historical traceability. They use superseded evaluation procedures and must not be represented as final R3 notebooks. |

## Install and verify (no reservoir simulations required)

The local verification ran with Python 3.13.5 and scikit-learn 1.8.0; the other tested dependency versions are pinned in `requirements.txt`. The original historical simulation environment is not completely known. Use a new environment:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/verify_release.py
python src/verify_opm.py
python src/verify_results.py
python -m unittest discover -s tests -v
```

Run verification on an untouched extracted copy first. `verify_opm.py` and `verify_results.py` regenerate CSV audit files; differences in numerical environment may change outputs. Use a separate working copy for new runs. The manifest is for the as-delivered files. `--strict` deliberately fails until the missing original R3 evidence and reported-result discrepancies are resolved. It is not a substitute for independent release review.

## Generate decks and extract verified simulator outputs

Original template and include files were recovered from `model_archive.zip`, nested in the 300-case diagnostic archive. Rendering the original template with sampled inputs reproduced all four recovered `.DATA` files byte-for-byte. All eight include references in each rendered deck resolved. No simulator was run in this packaging session.

Render archived inputs with preserved case IDs (does not execute Flow):

```bash
python src/render_cases.py --design LHS --n 300 --cases LHS_300_279 LHS_300_282 --out runs/rendered_lhs300
```

Omit `--cases` to render the entire selected design/size. Use each of `--design LHS` and `--design Random` with `--n 50`, `100`, `200`, `300` to create all 1,300 case decks. Each run directory includes the exact input manifest and local include dependencies.

For a new diagnostic replay on an appropriately configured Linux/WSL machine, install OPM Flow separately, confirm its version and MPI support, then use an explicit executable path (example path only):

```bash
python src/run_flow.py --rendered runs/rendered_lhs300 --out runs/replay_lhs300 --flow /usr/bin/flow --ranks 2 --threads 1 --cases LHS_300_279 LHS_300_282
```

The replay interface is supplied but was not executed here. It preserves command records and outputs, fails on a nonzero exit code or missing/invalid completion evidence, and checks day 755. The original 200-case reruns used four MPI ranks and the 300-case reruns used two, one OpenMP thread per rank. See the recovered original runners for their exact commands. The historical generator had a seven-rank, ten-case batch launch and deleted run files; its hard-coded executable path, unconditional extraction of the last saved summary record, deletion policy and unchecked `os.system` status are not recommended for new runs. Preserve it as provenance rather than running it unchanged.

**Schedule detail to reconcile in the manuscript:** The recovered deck prescribes sampled `qg` for 220 SAG gas-injection days and a fixed 2,000 Mscf/d rate for the final 20-day gas period. Pilot gas injection also includes the 181-day pre-SAG stage at 1,000 Mscf/d. Pilot solution injection includes 120 days at `qs` plus fixed pre-SAG water stages. These are verified from the diagnostic records, not proof of every historical run's trajectory. The reported target is cumulative field gas injection minus production at day 755, not a component-resolved permanent CO₂ storage inventory.

## Refit smart proxy models

The analysis runner is a new reconstruction of the documented R3 procedures. It uses training-only preprocessing, fixed estimator seed 7, partition seeds 7, 8, 10, 21, 42, pooled within-repetition RMSE/R², and sample SD across repetitions. Each new run uses a new directory. No original manuscript result is overwritten.

```bash
python src/prepare_data.py
python src/evaluate.py --experiment sizes --models MLP --out runs/sizes_mlp
python src/evaluate.py --experiment fixed --out runs/fixed
python src/evaluate.py --experiment comparative --models OLS Quadratic --out runs/baselines
python src/evaluate.py --experiment gas_balance --out runs/gas_balance
```

The following additional commands are available. Some are computationally intensive; the complete original final run configurations/records have not been recovered, and these paths are not all independently validated against the final manuscript:

```bash
python src/evaluate.py --experiment flagged --out runs/flagged
python src/evaluate.py --experiment sizes --out runs/sizes_all
python src/evaluate.py --experiment nested --out runs/nested
python src/evaluate.py --experiment matched --out runs/matched
python src/evaluate.py --experiment stacking --out runs/stacking
python src/evaluate.py --experiment ofat --out runs/ofat
python src/evaluate.py --experiment comparative --out runs/eight_models
python src/evaluate.py --experiment tuning --out runs/tuning
```

Each run exports predictions, IDs, fit logs, pooled metrics and environment information. The optional tuning branch also exports candidate scores; its precise final settings and results still require comparison against original R3 run records. For a simple audit plot:

```bash
python src/plot_results.py --summaries runs/sizes_mlp/summary_metrics.csv --out runs/plots/sizes_mlp
```

The delivered plots are newly generated audit figures, not a claim of identical manuscript panel styling. `PaperIII_R3_Reproduction_Checks.ipynb` provides a notebook interface to these steps.

## Verified numerical agreement and unresolved differences

See `validation/manuscript_comparison.csv`. As delivered, **106 of 110** tested scalar values match the manuscript at their stated rounding precision. This includes the MLP size-study means, both fixed common-reference populations in Table 3, OLS/quadratic/GBR/RF Table 5 results, MLP gas Table 5 results, and complementary gas-balance calculations. Four discrepancies concern the oil-production MLP mean RMSE and sample SD under each sampling design. These are retained rather than adjusted to match. Exact rerun comparisons require the original final code, environment and stored predictions. All four recovered binary summaries independently read at day 755 and agree with the full-precision extracted endpoint records.

Missing evidence includes the eight additional neighbor rerun records; the original final R3 prediction/split/configuration files for the remaining experiments (including the full eight-model and tuning benchmarks); and the completed Borehole benchmark source and outputs. An older 29 November reproduction archive was recovered but its main ML results are superseded and are **not** treated as final R3 evidence. The old archive's full source is accessible to its owner at the Drive location recorded in `docs/recovered_archive_provenance.json`.

## Data scope and license

The proxy evaluates the adapted reservoir simulator, not field-validated forecasting. Field-derived deck and dataset redistribution requires the authors' and relevant data owners' permission. The destination repository already contains a GPLv3 LICENSE for its code; preserve that existing file and confirm its applicability before release. This package does not grant a new license for third-party reservoir data or model inputs. Do not publish private author records, submission letters, credentials or unapproved field-model files. No repository contents or visibility were changed by creating this package.
