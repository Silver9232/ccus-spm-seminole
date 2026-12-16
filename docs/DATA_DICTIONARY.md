# Dataset dictionary

`data/historical/{LHS,Random}_{50,100,200,300}.csv` are raw files. Analysis copies add a stable ID derived from original 1-based row order. `Random_...` and `LHS_...` are distinct IDs; older records may use `RANDOM_...`.

| Column | Unit / meaning |
|---|---|
| Gas Rate | Mscf/day, qg; prescribed range 600–1500 |
| Water Rate | stb/day, surfactant-solution rate qs; prescribed range 200–500 |
| Foam Concentration | lb/Mscf, fc; prescribed range 0.1–10 |
| Gas Retained | Mscf, FGIT minus FGPT, complete 755-day period |
| Oil Produced Volume | stb, FOPT |
| Gas Injected Volume | Mscf, FGIT |
| Gas Produced Volume | Mscf, FGPT |
| case_id | Stable ID generated from original row order |
| auxiliary_status | Historical or verified diagnostic replacement |

The CSVs do not specify exact standard reference conditions; do not add an unverified conversion. The three inputs are the only predictors in the main regression models. Full-precision replacement of four outputs is recorded in `endpoint_replacements.csv`. No rows are removed from the corrected datasets. Z-scores use sample SD and are a diagnostic tool. Sample SD normalization uses the complete target dataset for each design, as reported in the manuscript.

`validation/*/split_ids.csv` contains fit and evaluation IDs, separated by experiment, design, configuration, repetition, fold and evaluation partition. The omitted/unused cases are the complement of fit and evaluation populations where appropriate. In common-reference tests, evaluation data contain both designs. Metrics use predictions pooled within each repetition before calculating RMSE and R²; reported variability uses sample SD across repetitions.
