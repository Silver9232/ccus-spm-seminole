# Reproduction scope and release limitations

Manuscript baseline: `ECMX-D-26-00617_R3_WithMarks(2).docx` (R3). This distribution is a consolidated, de-identified **partial reproduction candidate**, not an exact recovery of all original final R3 experiments. Report the limits explicitly in the manuscript/response letter. Preserve unfavorable or divergent results.

| Assessment | Evidence and outstanding work |
|---|---|
| Eight historical datasets | Byte-preserved with recorded source hashes; 1,300 observations. |
| Corrected LHS endpoints | Full-precision field-level diagnostic records retained; all sampled inputs unchanged. Original identifying binary summaries and logs withheld. |
| Simulation inputs | Generic template and eight include files; all 1,300 cases render; four example decks match regenerated versions. Static checks against the original model were documented during de-identification. Live OPM Flow replay and comparison of convergence, controls and endpoint volumes are pending. |
| Three flagged and one neighboring diagnostic cases | Archived field-level completion and endpoint checks retained without identifying paths. These are not new generic-deck simulations. |
| Eight other neighboring reruns / Figure 4 | Original diagnostic records not recovered. Obtain authorized, de-identified endpoint and completion evidence and final plotting code. Do not infer values from a figure. |
| Figure 5 flagged treatment | Reconstructed implementation; final metric equivalence not established. |
| Figure 6 dataset sizes | MLP independent-design means reproduced to manuscript precision. Other learners and nested experiment require reconciliation. |
| Figures 7–8 matched reference | Reconstructed protocol; exact partition initialization and reported results not confirmed. |
| Table 3 fixed reference | All checked mean/SD values agree at reported precision (24 pairs). |
| Figure 9 stacking / Figure 10 OFAT / Table 4 tuning | Reconstruction supplied; final original execution records and metrics still require verification. |
| Table 5 comparative assessment | OLS, quadratic, GBR, RF and MLP gas metrics agree; four MLP oil values differ. GPR and hybrid results not independently verified here. |
| Supplementary gas-balance analysis | Principal complementary regression values and normalized quantities agree. |
| Borehole benchmark | Final executed notebook, datasets, predictions and metrics not recovered. Add the exact verified final experiment, not a placeholder or a different benchmark. |
| Historical runtime | Exact timing boundaries and original full hardware records incomplete. Do not infer measured end-to-end speedup from reconstruction timings. |
| Redistribution and de-identification | Owner authorization is conditional on removal of identifiers. Confirm the approach and permitted scope. The publication/context and geology can still reveal provenance. Never upload original identifiers, mappings, coordinate offsets or unsanitized archives. |
| Publication | Check that the final GitHub commit contains only the approved files; if earlier identifying files were pushed, deletion in a later commit is insufficient to remove history. Verify anonymous clone and all dependencies. Do not label the package fully reproducible until the outstanding evidence is resolved. |

## Reconstruction decisions

- Fixed common references: selection of 30 cases uses observed pooled input ranges; selection of 60 uses prescribed design ranges. These rules were inferred from recovered code and reproduce the reported Table 3 values. No output information is used for selection. The fixed-reference `seed` field in the saved metrics records development refit ordinal 1–5, not five different partition seeds.
- The comparative 216-case outer-fold training allocation is recovered from earlier code: `default_rng(SeedSequence([seed, fold, 215]))`, permutation of outer development indices, then sort the first 216. Thirty observations are evaluated and 54 remain unused in each outer fold.
- The GPR kernel and scaling settings derive from earlier code; final settings and metrics require confirmation. Fixed hybrid RidgeCV uses the declared candidate coefficients and default RidgeCV scoring; exact original final configuration remains to be reconciled. Nested subset, flagged-assignment and repeated maximin initialization choices in the reconstruction require confirmation against original final records.
- Candidate selection uses training-only inner folds. The component scores are reused for random and grid comparison. The current tuning log records candidate and selection scores; it does not reproduce the complete original fit-warning and selection audit.
- The reconstruction environment is pinned separately from any unrecovered original environment. All metrics use original units. Do not alter values or choose a favorable seed to eliminate the four remaining Table 5 discrepancies. The archived mean RMSE and SD pairs for LHS oil (45.98 ± 1.01 stb) and Random oil (43.24 ± 0.93 stb) differ from reconstructed pairs (45.96 ± 1.07 and 42.81 ± 0.98 stb, respectively).
- `validation/diagnostic_reference_checks.csv` contains archival binary-summary checks, not live verification of the public input decks. The original source paths were removed. `simulator/static_validation.json` records the earlier static comparison with the withheld model. Current static checks and new executions are separate.

## Before calling the release complete

Obtain the remaining original records, reconcile the four metric differences, replay the generic decks in a comparable OPM Flow environment, verify the supplementary material and benchmark, confirm authorized redistribution, and generate a new file manifest for the final release. Keep raw simulator outputs local unless reviewed and specifically approved for publication. Only publish the generic model inputs provided here, not an older archive or mixed simulator directory.
