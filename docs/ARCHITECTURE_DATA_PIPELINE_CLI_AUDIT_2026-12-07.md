# SMARTBIO_PRO Architecture, Data Pipeline and CLI Audit

**Audit date:** 2026-12-07  
**Base branch reviewed:** `main`  
**Base commit reviewed:** `d39fab77c050b9ecd38cac87a97500dcefdf4c73`  
**Audit branch:** `codex/architecture-data-cli-audit-20261207`  
**Scope:** Repository-level review of the documented architecture, package configuration, CLI entry points, data-governance rules, quantitative readiness contracts, CI workflow, and relevant branch history.

## 1. Executive assessment

SMARTBIO_PRO already contains a substantial research-software foundation. It has separate hemoglobin and bilirubin branches, a canonical metadata contract, explicit target/reference provenance checks, ROI type and geometry validation, acquisition metadata checks, patient-aware split controls, quality and optical audit paths, and a frozen-benchmark protocol.

The appropriate next step is **controlled consolidation and operational hardening**, not a rewrite and not a new model benchmark. Existing contracts should remain authoritative. New work must reduce ambiguity between the local-data workflow, generated reports, and CLI commands without weakening any scientific gate.

The repository describes the system as a non-diagnostic research prototype. This audit preserves that claim boundary.

## 2. Confirmed strengths

- The README documents an explicit RAW → discovery → mapping → canonical data → integrity audit → patient-level split → ROI/features → physics guardrails → calibration/model/evaluation flow.
- Hb and bilirubin are declared as separate target-specific branches with distinct units and ROI contracts.
- The canonical schema includes source, reference, ROI, image-dimension, device, illumination, and acquisition fields.
- The target provenance contract requires explicit source, reference method, reference measurement identity, and an allowed reference type; missing provenance is not silently promoted to laboratory provenance.
- The quantitative readiness path invokes canonical validation with both target-provenance and ROI-provenance requirements and also checks quantitative acquisition metadata.
- The frozen benchmark protocol is explicitly protocol-only until source, provenance, acquisition, ROI, integrity, and partition gates pass.
- The CI workflow compiles source and runs pytest on Python 3.10, 3.11, and 3.12 for pushes and pull requests.
- The latest main commit is the merge of PR #76. The repository currently has no open pull requests in the queried GitHub view.

## 3. Findings requiring attention

### A. Local output-path governance

The current `.gitignore` ignores `reports/*`, `outputs/`, and selected data subdirectories, but it does **not** establish a general ignore rule for `data/local_reports/`. A local report placed there may therefore appear as an untracked file unless separately ignored.

The `neojaundice-audit` CLI accepts an arbitrary `--output` path, creates its parent directory, and writes the aggregate JSON report there. Its optional `--canonical-output` writes a canonical CSV. The command does not itself enforce that output paths are local-only or Git-ignored.

**Required hardening:** define one documented, cross-platform local-artifact location and central path policy; reject unsafe tracked-repository destinations for sensitive/generated outputs; keep raw inputs read-only; make overwrite behavior explicit. Do not change existing local datasets or move user files as part of this work.

### B. Runtime and CI compatibility coverage

The package declares Python `>=3.10`, while CI currently tests 3.10–3.12. The user's current local environment is Python 3.14.7 and has passed the repository test suite, but the CI matrix does not yet provide a reproducible 3.14 compatibility signal.

**Required hardening:** validate the supported Python/dependency matrix before changing it. Add newer Python versions to CI only after confirming dependency wheels and test compatibility; do not narrow the declared support range without evidence.

### C. Dependency-source consistency

`pyproject.toml` declares runtime dependencies including `pyarrow`, while `requirements.txt` lists a separate set and omits `pyarrow` (and also includes pytest as a general requirement, whereas pytest is a development extra in the package metadata).

**Required hardening:** establish a single source of truth for runtime and development dependencies, or document why the two installation paths intentionally differ. Verify editable installation and CI installation from a clean environment before removing or changing either file.

### D. CLI workflow discoverability and safety

The CLI exposes multiple stages, including descriptive audits, preflights, optical audits, and the executable scientific experiment. The README gives a high-level first-run path, but it does not yet function as a complete operator runbook with safe/unsafe stage labels, expected outputs, path rules, and stop conditions for each dataset adapter.

**Required hardening:** add a concise command reference and dataset-specific runbooks. Mark commands that write files, commands that only inspect, and commands that can execute quantitative experiments. Provide copy-ready Windows PowerShell and Git Bash examples only after path behavior has been tested on both.

### E. Branch hygiene

Several historical phase branches are behind or have diverged substantially from current `main`. They must not be treated as safe integration bases without a fresh comparison and explicit review. The current audit branch is created directly from `main`; no old phase branch is being merged or rewritten as part of this audit.

## 4. NeoJaundice-specific status boundary

The local NeoJaundice inspection performed by the project operator found consistent source-to-canonical row and patient mapping and a patient-disjoint split manifest. Those computational checks do not establish the biological identity or traceability of the `blood(mg/dL)` target.

The inspected adapter sets bilirubin as the canonical biomarker but leaves target/reference provenance and ROI details incomplete, and the inspected local canonical table has `roi_type=unknown` with no ROI coordinates. The permitted bilirubin ROI labels in the current code are forehead, sternum, and abdomen. No anatomical ROI may be inferred from image content or filenames without an appropriate validated procedure and review.

Accordingly, NeoJaundice remains descriptive/development-only until the source target's biological meaning and reference method are independently established and a defensible ROI provenance path is available. No benchmark or clinical-performance claim is authorized by this audit.

## 5. Recommended implementation sequence

### Stage 0 — Preserve and baseline
- Keep `main` unchanged.
- Keep raw datasets and existing local reports untouched.
- Record the current base commit and verify the working tree before each local operation.
- Do not merge historical phase branches wholesale.

### Stage 1 — Local artifact and path policy
- Define a platform-neutral local artifact root using standard-library path resolution.
- Centralize safe output-path validation for reports and generated canonical artifacts.
- Ensure sensitive reports and generated local canonical tables are Git-ignored by policy.
- Add tests for Windows-style paths, Git Bash/Windows Python path resolution, existing-output behavior, and paths inside/outside the repository.
- Never silently overwrite an existing report or canonical file.

### Stage 2 — CLI contract and operator documentation
- Document each command's purpose, input contract, output contract, side effects, and scientific status.
- Separate read-only inspection from commands that write artifacts.
- Add safe command examples for Windows and POSIX-like shells.
- Keep `scientific-experiment` behind all existing readiness and freeze gates.

### Stage 3 — Data pipeline consolidation
- Keep source adapters explicit and biomarker-specific.
- Preserve source values, units, identities, and conversion provenance.
- Add image-dimension enrichment only as derived metadata with source-file hashes and tests; never fabricate anatomical ROI or reference provenance.
- Keep raw data immutable and all exclusions explicit, reviewable, and hash-based.

### Stage 4 — CI and packaging consistency
- Reconcile dependency declarations.
- Validate the supported Python matrix, including the user's local runtime.
- Add path-policy and CLI smoke tests without requiring private/raw datasets.
- Retain the full test suite and current scientific safety checks.

### Stage 5 — Review and release
- Run tests and static checks on the feature branch.
- Inspect the complete diff and generated documentation.
- Open a draft PR for review only after the branch is stable.
- Do not merge without explicit user approval.

## 6. Stage 1 implementation update — local output safety

The first implementation increment is now present on the audit branch:

- `src/smartbio/output_policy.py` centralizes output validation for CLI commands.
- Output targets inside a Git worktree are accepted only when `git check-ignore` confirms that the path is ignored. Paths outside a worktree remain supported.
- Existing files, directories, and symlinks are rejected to prevent silent overwrite.
- `data/raw/` is explicitly blocked as an output destination, even though it is Git-ignored.
- Multiple outputs (for example, NeoJaundice report + optional canonical CSV, and all split partitions) are validated before the command creates any output.
- The policy is applied to canonicalization, audit, split, feature extraction, exclusion drafts, NeoJaundice audit, preflights, SEWA ingestion, experimental intake, optical audit, scientific experiment, quality audit, freeze audit, and physics audit.
- `outputs/local/` is the documented default destination convention; the existing repository ignore rule already covers `outputs/`.
- `tests/test_output_policy.py` covers paths outside Git, ignored and unignored paths inside Git, no-overwrite behavior, multiple-target validation, missing Git fail-closed behavior, and CLI integration.

**Verification status:** the initial compatibility issue was corrected while preserving the existing `exclusions-draft` refusal messages. The final branch revision passed the full CI workflow on Python 3.10, 3.11, 3.12, 3.13, and 3.14: `compileall` succeeded and all 498 tests passed on each version. Both the push workflow and the draft pull-request workflow completed successfully. No local raw dataset was read or modified by these code/documentation changes. Windows/Git Bash path behavior still needs confirmation on the operator's local clone before this path policy is treated as released.

## 7. Acceptance criteria

This work is complete only when:

1. `main` remains unchanged until an approved PR merge.
2. Raw images and source CSVs are not modified by audits or path-policy tests.
3. Generated sensitive reports cannot accidentally be committed through the documented workflow.
4. CLI output paths behave consistently on Windows and POSIX-like shells.
5. Existing output files are not overwritten silently.
6. Hb and bilirubin contracts remain separate and enforced.
7. Missing target/reference/ROI/acquisition provenance continues to fail closed.
8. No quantitative experiment runs unless all existing gates and the frozen protocol are satisfied.
9. CI tests the declared Python support matrix and installation paths.
10. Tests demonstrate software behavior only; they are not presented as clinical validation.

## 8. Explicit non-goals

- No model training or performance benchmark.
- No invented or inferred target provenance.
- No automatic anatomical ROI assignment.
- No modification, deletion, relocation, or upload of local raw datasets.
- No broad merge of historical branches.
- No direct changes to `main`, no automatic merge, and no clinical or regulatory claims.

---
**Audit status:** Initial repository review and Stage 1 CLI output-path implementation are complete on the feature branch; full CI verification and local Windows/Git Bash confirmation remain pending.
