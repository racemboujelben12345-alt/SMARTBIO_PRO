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
    SYNTHETIC_NOTICE, UNIT, build_freeze_record, generate_synthetic_dataset,
)

BOOTSTRAP = 1000
PERMUTATIONS = 1000
# Files whose bytes depend on where the run happens (logs echo absolute paths).
NOT_COMPARED = {"demo_manifest.json"}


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
    record = build_freeze_record(
        run_dir / "features.csv", {k: run_dir / v for k, v in partitions.items()},
        repo=ROOT, bootstrap=BOOTSTRAP, permutations=PERMUTATIONS)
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
    artefacts = {p.relative_to(run_dir).as_posix(): _sha256(p)
                 for p in sorted(run_dir.rglob("*")) if p.is_file() and p.parent.name != "logs"}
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
        },
        "artefact_sha256": artefacts,
    }
    (run_dir / "demo_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def compare_runs(first: dict, second: dict) -> dict:
    a, b = first["artefact_sha256"], second["artefact_sha256"]
    names = sorted((set(a) | set(b)) - NOT_COMPARED)
    different = [n for n in names if a.get(n) != b.get(n)]
    return {"artefacts_compared": len(names), "identical": len(names) - len(different),
            "different": different, "reproducible": not different}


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
