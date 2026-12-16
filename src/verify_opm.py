"""Verify generic input files and archived field-level references; does not run Flow."""
import argparse, csv, hashlib, re, sys, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from prepare_data import ROOT
SIM = ROOT / "simulator"
sys.path.insert(0, str(SIM))
from render_cases import render


def verify(all_cases=False):
    entries = {}
    for line in (SIM / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split("  ", 1)
        entries[name] = digest
    for name, digest in entries.items():
        path = SIM / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Simulator checksum mismatch: {name}")
    actual = {p.relative_to(SIM).as_posix() for p in SIM.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt" and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    if actual != set(entries):
        raise ValueError(f"Unindexed or missing simulator files: {actual ^ set(entries)}")
    expected = pd.read_csv(SIM / "expected_endpoints.csv").set_index("case_id")
    old = pd.read_csv(ROOT / "validation/diagnostic_reference_checks.csv").set_index("case_id")
    if set(expected.index) != set(old.index) or len(expected) != 4:
        raise ValueError("Reference cases disagree")
    np.testing.assert_array_equal(expected.day, np.full(4, 755))
    np.testing.assert_allclose(expected.gas_injected_Mscf - expected.gas_produced_Mscf, expected.gas_retained_Mscf, rtol=0, atol=1e-8)
    for field, original in [("gas_retained_Mscf", "Gas Retained"), ("oil_produced_stb", "Oil Produced Volume"), ("gas_injected_Mscf", "Gas Injected Volume"), ("gas_produced_Mscf", "Gas Produced Volume")]:
        np.testing.assert_allclose(expected[field], old.loc[expected.index, original], rtol=0, atol=1e-8)
    if not old.completion_banner.all() or not (old.elapsed_days == 755).all():
        raise ValueError("Historical completion record incomplete")
    diagnostics = pd.read_csv(ROOT / "data/diagnostics/diagnostic_endpoints.csv").set_index("case_id")
    for field, original in [("gas_retained_Mscf", "Gas Retained"), ("oil_produced_stb", "Oil Produced Volume"), ("gas_injected_Mscf", "Gas Injected Volume"), ("gas_produced_Mscf", "Gas Produced Volume")]:
        np.testing.assert_allclose(expected.loc[diagnostics.index, field], diagnostics["diagnostic_" + original], rtol=0, atol=1e-8)
    count = 0
    with tempfile.TemporaryDirectory() as temp:
        for design in ("LHS", "Random"):
            for n in (50, 100, 200, 300):
                selected = [cid for cid in expected.index if cid.startswith(f"{design}_{n}_")]
                if not all_cases and not selected:
                    continue
                out = Path(temp) / f"{design}_{n}"
                render(ROOT / f"data/historical/{design}_{n}.csv", design, n, out, None if all_cases else selected)
                for cid in selected:
                    regenerated = (out / "cases" / f"{cid}.DATA").read_bytes()
                    if regenerated != (SIM / "cases" / f"{cid}.DATA").read_bytes():
                        raise ValueError(f"Generic example differs from regenerated deck: {cid}")
                    names = regenerated.decode("ascii").split("WELSPECS", 1)[1].split("COMPDAT", 1)[0]
                    wells = re.findall(r"(?m)^\s*(\w+)\s+(?:PROD|WINJ|GINJ)\s+", names)
                    if len(wells) != 16 or len(set(wells)) != 16 or not all(re.fullmatch(r"P0[1-4]|I0[1-7][WG]", w) for w in wells):
                        raise ValueError("Non-generic well specification or unexpected well count")
                count += len(list((out / "cases").glob("*.DATA")))
    print(f"Verified {len(entries)} simulator checksums; rendered {count} generic cases; four example decks match exactly.")
    print("Four archived diagnostic endpoint rows agree across public reference tables.")
    print("No OPM Flow execution: numerical equivalence of the de-identified decks remains unverified.")
    return count


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--all-cases", action="store_true", help="Render all 1,300 historical input rows in temporary directories")
    verify(p.parse_args().all_cases)
