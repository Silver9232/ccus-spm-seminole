# Generic CO2 foam SAG reservoir simulation model

This directory contains a de-identified input-deck candidate for the simulation-to-proxy workflow. It is not a new calibrated model or a claim of field validation. The original model ownership remains with the University of Bergen; public redistribution is subject to owner approval of the de-identification approach and applicable data terms. No separate license for the underlying reservoir model is implied by a software license.

## Contents

- `generic_sag.mako`: parameterized OPM Flow input deck.
- `include/`: eight shared input files (grid, porosity, permeability, region indices, initial pressure and saturations, and summary requests).
- `cases/`: four ready-to-run example decks for the three flagged historical observations and one diagnostic control.
- `render_cases.py`: creates additional input decks from archived sampled inputs, without resampling or running the simulator.
- `expected_endpoints.csv`: original diagnostic field-level endpoint values for comparison, not outputs of fresh simulations with the de-identified decks.
- `read_endpoints.py`: extracts final field-level volumes and compares them with original endpoints when available.
- `static_validation.json`: executed input-equivalence checks. `SHA256SUMS.txt`: integrity of delivered files (excluding the manifest itself).

## De-identification and physical scope

Well identifiers were changed consistently in the active deck and summary requests. Names use `P01`–`P04` for producers and `I01`–`I07` with `W` and/or `G` phase suffixes for injectors. These 16 simulator identifiers represent 11 physical well locations. Original names, correspondence tables, original coordinate offsets, export comments, raw simulator logs, original binaries and nested source archives are not supplied. The model title and filenames are generic. Horizontal pillar coordinates were uniformly translated into a local coordinate frame; vertical coordinates, grid indices and all other active physical parameters were preserved. The required `FIELD` keyword specifies oilfield units, not a field name. Relative geometry and original schedule dates are retained for reproducibility. De-identification of the files does not guarantee anonymity of a field-derived geological model.

The three operating inputs are gas injection rate (Mscf/d), solution injection rate (stb/d) and foam concentration (lb/Mscf). The 755-day schedule, well completions, controls, fluid properties and foam parameters are retained, including the fixed gas injection rate in the final gas stage. Field-level gas retention is FGIT minus FGPT at day 755; it is not an estimate of permanent CO2 storage.

## Reproduce an example

Install OPM Flow separately in Linux or WSL. The original diagnostic runs used version 2026.04, 4 MPI ranks for the 200-case examples and 2 MPI ranks for the 300-case examples, with one OpenMP thread per rank. From repository root, with an MPI-enabled installation and the executable on PATH:

```bash
python src/run_flow.py --flow flow --ranks 2 --threads 1 --cases LHS_300_279 --out runs/replay_300_279
```

Or execute directly from `simulator/cases`:

```bash
cd simulator/cases
OMP_NUM_THREADS=1 mpirun -np 2 flow LHS_300_279.DATA --output-dir=../../runs/generic_LHS_300_279
cd ../..
python simulator/read_endpoints.py --base runs/generic_LHS_300_279/LHS_300_279 --case-id LHS_300_279
```

The runner retains the command, software version, MPI/thread configuration, logs and actual endpoint comparisons in a new output directory. It requires day 755 and the completion banner. It does not automatically certify numerical equivalence or convergence. Review the log, well controls, numerical behavior and differences in all four cumulative volumes. Keep generated outputs local.

## Render additional cases

```bash
python simulator/render_cases.py --inputs data/historical/LHS_300.csv --design LHS --n 300 --out runs/rendered_LHS_300
python src/run_flow.py --rendered runs/rendered_LHS_300 --flow flow --ranks 2 --threads 1 --cases LHS_300_279 LHS_300_282 --out runs/replay_selected
```

Use `--cases` in the renderer to restrict generation to selected IDs. The original sampled inputs are read in archived order; no resampling is performed. The renderer copies the eight include files and refuses to overwrite a directory. Use the appropriate dataset for each design and size. The root requirements file includes Mako.

## Validation

```bash
python src/verify_opm.py
python src/verify_opm.py --all-cases
```

These are static, non-simulation checks. They verify the supplied checksums, regenerate example decks and verify their include paths, and compare recorded original field-level diagnostic endpoints with the public reference tables. All 1,300 input rows can be rendered in temporary directories. The retained static-validation record documents the earlier comparison against the source model; original files are deliberately not distributed. Numerical equivalence after anonymization remains unverified until replay. Do not publish unsanitized original deck files, logs, well-name mappings, or original coordinate offsets.
