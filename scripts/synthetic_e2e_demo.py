"""End-to-end SMARTBIO PRO software demonstration on SYNTHETIC data only.

Runs the real CLI commands, in order, on a generated dataset that is labelled
SYNTHETIC everywhere:

  1. generate        synthetic images + canonical table (smartbio.synthetic_demo)
  2. audit           dataset audit, including the strict quantitative gate
  3. features        quality-gated optical features (thresholds unchanged)
  4. split           patient-level train / validation / test partitions
  5. freeze record   hashes of the canonical table and partitions (validation
                     partition used as the calibration partition)
  6. freeze-audit    freeze-record audit
  7. scientific-experiment
                     frozen, patient-level experiment with intercept-only baseline

No real dataset is read and nothing outside the run folder is written. The
metrics describe software behaviour on generated data. They are not analytical,
clinical or real-world performance.

Usage:
  python scripts/synthetic_e2e_demo.py --output outputs/demo/run1
  python scripts/synthetic_e2e_demo.py --output outputs/demo/repro --check-reproducible

--check-reproducible runs the whole chain twice (run_a, run_b) and compares the
SHA-256 of every artefact. The output folder must be new and, inside the
repository, git-ignored (outputs/ is).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from smartbio.output_policy import OutputPathError, validate_output_paths  # noqa: E402
from smartbio.synthetic_demo import (  # noqa: E402
    ALPHA, BIOMARKER, DATA_ORIGIN, DATASET_NAME, DATASET_VERSION, FEATURES, MODEL,
    SYNTHETIC_NOTICE, UNIT, UncommittedSourceError, build_freeze_record,
    generate_synthetic_dataset, software_state,
)

BOOTSTRAP = 1000
PERMUTATIONS = 1000
# What the reproducibility check compares, and why two kinds of file are left out
# of the artefact count (174 files for the default demo: 160 images, canonical
# and feature tables, 3 partitions, 6 audit files, freeze record, freeze audit,
# report):
# - demo_manifest.json is the index of the comparison: it holds the SHA-256 of
#   every compared artefact, so it is derived from them and adds no independent
#   evidence; a file also cannot list its own hash.
# - logs/*.log are console transcripts of each CLI step, not pipeline outputs.
#   Their stdout repeats JSON already compared as artefacts; their stderr holds
#   whatever Python and the libraries print (deprecation or runtime warnings),
#   which depends on the installed environment rather than on the pipeline.
#   They are hashed and compared separately, as information that never sets the
#   verdict. (An earlier comment said the logs echo absolute paths; the
#   2026-12-07 runs showed they do not, and that both kinds of file were
#   identical between runs.)
NOT_COMPARED = {"demo_manifest.json"}
LOG_DIR = "logs"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _cli(run_dir: Path, step: str, *args: str) -> dict:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONHASHSEED": "0"}
    command = [sys.executable, "-m", "smartbio.cli", *args]
    result = subprocess.run(command, cwd=run_dir, env=env, capture_output=True, text=True)
    (run_dir / "logs").mkdir(exist_ok=True)
    (run_dir / "logs" / f"{step}.log").write_text(
        result.stdout + ("\n--- stderr ---\n" + result.stderr if result.stderr else ""),
        encoding="utf-8")
    if result.returncode != 0:
        raise SystemExit(f"DEMO STOPPED at {step}: {result.stderr.strip()[-400:]}")
    return {"step": step, "command": "smartbio " + " ".join(args), "returncode": 0}


def run_demo(run_dir: Path) -> dict:
    # Fail before writing anything: the freeze record must name committed code.
    state = software_state(ROOT)
    if not state["clean"]:
        raise SystemExit(
            f"DEMO REFUSED: the working tree is not clean (commit {state['commit']}, "
            f"{state['modified_files']} modified, {state['untracked_files']} untracked). "
            "Commit every source change, then run the demo.")
    run_dir.mkdir(parents=True, exist_ok=False)
    steps = []
    generate_synthetic_dataset(run_dir)
    steps.append({"step": "generate", "command": "smartbio.synthetic_demo.generate_synthetic_dataset",
                  "returncode": 0})
    steps.append(_cli(run_dir, "audit", "audit", "--metadata", "canonical.csv",
                      "--output", "audit"))
    steps.append(_cli(run_dir, "features", "features", "--metadata", "canonical.csv",
                      "--output", "features.csv", "--quality-gated"))
    steps.append(_cli(run_dir, "split", "split", "--metadata", "features.csv",
                      "--output", "split/demo"))
    partitions = {
        "train": Path(f"split/demo_{BIOMARKER}_train.csv"),
        "calibration": Path(f"split/demo_{BIOMARKER}_validation.csv"),
        "test": Path(f"split/demo_{BIOMARKER}_test.csv"),
    }
    try:
        record = build_freeze_record(
            run_dir / "features.csv", {k: run_dir / v for k, v in partitions.items()},
            repo=ROOT, bootstrap=BOOTSTRAP, permutations=PERMUTATIONS)
    except UncommittedSourceError as exc:
        raise SystemExit(f"DEMO STOPPED at freeze_record: {exc}") from exc
    (run_dir / "freeze_record.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    steps.append({"step": "freeze_record", "command": "smartbio.synthetic_demo.build_freeze_record",
                  "returncode": 0})
    part_args = ["--canonical", "features.csv", "--train", str(partitions["train"]),
                 "--calibration", str(partitions["calibration"]), "--test", str(partitions["test"])]
    steps.append(_cli(run_dir, "freeze_audit", "freeze-audit", "--record", "freeze_record.json",
                      *part_args, "--output", "freeze_audit.json"))
    steps.append(_cli(
        run_dir, "scientific_experiment", "scientific-experiment",
        "--freeze-record", "freeze_record.json", *part_args,
        "--dataset", DATASET_NAME, "--dataset-version", DATASET_VERSION,
        "--split-protocol", "patient-level-train-calibration-frozen-test",
        "--biomarker", BIOMARKER, "--unit", UNIT, "--features", ",".join(FEATURES),
        "--intercept-only-baseline", "--model", MODEL, "--calibration-id", "none",
        "--alpha", str(ALPHA), "--seed", "42",
        "--bootstrap", str(BOOTSTRAP), "--permutations", str(PERMUTATIONS),
        "--output", "report.json"))

    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    freeze_audit = json.loads((run_dir / "freeze_audit.json").read_text(encoding="utf-8"))
    data_audit = json.loads((run_dir / "audit" / "FINAL_DATA_AUDIT.json").read_text(encoding="utf-8"))
    files = [p for p in sorted(run_dir.rglob("*")) if p.is_file()]
    artefacts = {p.relative_to(run_dir).as_posix(): _sha256(p)
                 for p in files if p.parent.name != LOG_DIR}
    logs = {p.relative_to(run_dir).as_posix(): _sha256(p)
            for p in files if p.parent.name == LOG_DIR}
    manifest = {
        "data_origin": DATA_ORIGIN,
        "synthetic_notice": SYNTHETIC_NOTICE,
        "dataset_name": DATASET_NAME,
        "steps": steps,
        "checks": {
            "freeze_audit_valid": freeze_audit.get("valid"),
            "report_freeze_verified": report.get("freeze_verified"),
            "baseline_freeze_verified": (report.get("covariate_baseline") or {}).get("freeze_verified"),
            "image_content_check": (report.get("image_content_check") or {}).get("status"),
            "n_test_patients": report.get("n_test_patients"),
            # Each label is written by the CLI from the rows it read.
            "data_origin_audit": data_audit.get("data_origin"),
            "data_origin_freeze_audit": freeze_audit.get("data_origin"),
            "data_origin_report": report.get("data_origin"),
            "software_tree_clean": record.get("software_tree_clean"),
        },
        "artefact_sha256": artefacts,
        "log_sha256": logs,
    }
    (run_dir / "demo_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def compare_runs(first: dict, second: dict) -> dict:
    a, b = first["artefact_sha256"], second["artefact_sha256"]
    names = sorted((set(a) | set(b)) - NOT_COMPARED)
    different = [n for n in names if a.get(n) != b.get(n)]
    la, lb = first.get("log_sha256", {}), second.get("log_sha256", {})
    log_names = sorted(set(la) | set(lb))
    return {"artefacts_compared": len(names), "identical": len(names) - len(different),
            "different": different, "reproducible": not different,
            "logs_informational": {
                "compared": len(log_names),
                "different": [n for n in log_names if la.get(n) != lb.get(n)],
                "note": "Logs never set the verdict; see NOT_COMPARED in the script.",
            }}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", required=True)
    parser.add_argument("--check-reproducible", action="store_true")
    args = parser.parse_args(argv)
    try:
        validate_output_paths([args.output], command="SYNTHETIC DEMO")
    except OutputPathError as exc:
        raise SystemExit(str(exc)) from exc
    out = Path(args.output).resolve()
    if not args.check_reproducible:
        manifest = run_demo(out)
        print(json.dumps({"data_origin": DATA_ORIGIN, "output": str(out), **manifest["checks"]}, indent=2))
        return 0
    first, second = run_demo(out / "run_a"), run_demo(out / "run_b")
    result = {"data_origin": DATA_ORIGIN, **compare_runs(first, second), "checks": first["checks"]}
    (out / "reproducibility.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["reproducible"] else 1


if __name__ == "__main__":
    sys.exit(main())
