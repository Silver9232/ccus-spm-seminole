"""Replay generic decks with a separately installed OPM Flow; output stays outside release files."""
import argparse, csv, hashlib, json, os, platform, re, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
from prepare_data import ROOT
sys.path.insert(0, str(ROOT / "simulator"))
from read_endpoints import read


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rendered", default=str(ROOT / "simulator"), help="Directory containing cases/ and include/")
    p.add_argument("--out", required=True, help="New output directory (use runs/)")
    p.add_argument("--flow", default="flow", help="Executable name on PATH or absolute path")
    p.add_argument("--ranks", type=int, default=1)
    p.add_argument("--threads", type=int, default=1)
    p.add_argument("--cases", nargs="+", required=True)
    a = p.parse_args()
    source, out = Path(a.rendered).resolve(), Path(a.out).resolve()
    executable = shutil.which(a.flow)
    if executable is None or a.ranks < 1 or a.threads < 1:
        p.error("Flow executable not found or invalid parallel configuration")
    flow = Path(executable).resolve()
    if a.ranks > 1 and shutil.which("mpirun") is None:
        p.error("MPI launcher not found")
    if len(set(a.cases)) != len(a.cases) or not all(re.fullmatch(r"(?:LHS|Random)_(?:50|100|200|300)_\d{3}", c) for c in a.cases):
        p.error("Invalid or repeated case identifiers")
    for cid in a.cases:
        if not (source / "cases" / f"{cid}.DATA").is_file():
            p.error(f"Missing input deck: {cid}")
    # A new directory only; never overwrite delivered inputs or a previous run.
    out.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source / "include", out / "include")
    (out / "cases").mkdir()
    for cid in a.cases:
        shutil.copyfile(source / "cases" / f"{cid}.DATA", out / "cases" / f"{cid}.DATA")
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = str(a.threads)
    version = subprocess.check_output([str(flow), "--version"], text=True, stderr=subprocess.STDOUT, env=env)
    (out / "environment.json").write_text(json.dumps(dict(flow_version=version, executable_sha256=hashlib.sha256(flow.read_bytes()).hexdigest(), ranks=a.ranks, threads=a.threads, platform=platform.platform()), indent=2))
    with (ROOT / "simulator/expected_endpoints.csv").open(newline="") as f:
        references = {r["case_id"]: r for r in csv.DictReader(f)}
    rows, differences = [], []
    def save(name, records):
        if records:
            with (out / name).open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(records[0])); w.writeheader(); w.writerows(records)
    for cid in a.cases:
        deck = out / "cases" / f"{cid}.DATA"
        dest = out / "output" / cid
        dest.mkdir(parents=True)
        command = (["mpirun", "-np", str(a.ranks)] if a.ranks > 1 else []) + [str(flow), deck.name, "--output-dir=" + str(dest)]
        (dest / "command.json").write_text(json.dumps(command))
        (dest / "started.txt").write_text(datetime.now(timezone.utc).isoformat())
        print(f"Running {cid}", flush=True)
        with (dest / "console.log").open("w") as f:
            result = subprocess.run(command, cwd=deck.parent, env=env, stdout=f, stderr=subprocess.STDOUT)
        (dest / "exit-code.txt").write_text(str(result.returncode))
        (dest / "finished.txt").write_text(datetime.now(timezone.utc).isoformat())
        if result.returncode:
            raise RuntimeError(f"{cid} failed; see {dest / 'console.log'}")
        specs = [x for x in dest.iterdir() if x.suffix.upper() == ".SMSPEC" and x.stem.upper() == cid.upper()]
        if len(specs) != 1:
            raise RuntimeError(f"{cid}: missing or ambiguous summary file")
        actual = read(specs[0].with_suffix(""))
        rows.append(dict(case_id=cid, **actual))
        save("replay_endpoints.csv", rows)
        if cid in references:
            for k, v in actual.items():
                ref = float(references[cid][k]); delta = v-ref
                differences.append(dict(case_id=cid, metric=k, original_reference=ref, replay=v, difference=delta, relative_difference_pct=100*delta/ref if ref else ""))
            save("endpoint_comparison.csv", differences)
        print(f"{cid}: completed day 755. Review convergence and endpoint differences before claiming equivalence.", flush=True)


if __name__ == "__main__":
    main()
