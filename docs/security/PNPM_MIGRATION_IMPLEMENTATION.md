# SMARTBIO_PRO — SDK 54 pnpm Migration Implementation

**Date:** 2026-12-10  
**Branch:** `security/pnpm-migration-sdk54-20261210`  
**Base:** `security/dependency-audit-20261210` (PR #101 head)  
**Package manager:** pnpm 12.27.0  
**Expo baseline:** SDK 54 — no Expo SDK upgrade in this change.

## 1. Scope

This branch migrates the JavaScript/TypeScript monorepo workspace from npm to a pinned pnpm workspace while keeping the mobile app on its existing Expo SDK 54 dependency set.

The migration includes the root workspace scripts, lockfile, CI workflows, Windows launcher and setup/deployment documentation.

It does not include:
- Expo SDK 55 or later.
- Changes to mobile/API source code or app feature behavior.
- Dependency overrides or forced dependency resolutions.
- Changes to scientific Python code, datasets, model logic, or research results.
- Android/iOS native build validation, production release, or clinical validation.

## 2. Package-manager configuration

The root `package.json` now declares:

- `packageManager: pnpm@12.27.0`.
- `engines.node: >=20.19.0`.
- Workspace scripts call API and Mobile using explicit `pnpm --filter` commands.

The root `pnpm-workspace.yaml` declares `apps/*`, uses `nodeLinker: hoisted`, and permits the existing `esbuild` build script. This is the exact install layout exercised in the disposable SDK 54 and SDK 55 comparisons.

The committed npm `package-lock.json` was removed and a pnpm v9 lockfile was generated from the unchanged SDK 54 package manifests. The committed lockfile is authoritative; CI uses `pnpm install --frozen-lockfile`.

## 3. Bootstrap and verification evidence

Bootstrap run: https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48508716524  
Lockfile artifact: https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48508716524/artifacts/16385177922

The bootstrap workflow refreshed the latest migration-branch revision, generated the pnpm lockfile, removed all workspace `node_modules`, then performed a clean `pnpm install --frozen-lockfile`. pnpm reported that the lockfile was up to date and skipped dependency resolution. The workflow committed the lockfile and removed its one-time bootstrap workflow.

Checks performed in that run:

| Check | Result |
|---|---:|
| pnpm 12.27.0 install | Passed |
| Clean frozen-lockfile reinstall | Passed |
| Expo Doctor on SDK 54 | **18/18 passed** |
| API typecheck | Passed |
| Mobile typecheck | Passed |
| API build | Passed |
| API tests | **7/7 passed** |
| Mobile tests | **7/7 passed** |
| Expo Web export | Passed |

The corresponding commands used direct pnpm workspace execution, including `pnpm --filter` for API and Mobile; root scripts were also exercised after conversion.

## 4. Dependency-audit interpretation

The pnpm audit JSON was captured and parsed successfully. It contained **37 advisory records**: 11 Moderate, 26 High, 0 Critical. The pnpm audit command returned exit code 1 because advisories were present. This is an auditable finding state, not an installation or parsing failure and **not a clean security audit**.

Do not directly compare this count to the npm audit summary from the prior baseline as if they were the same unique-vulnerability measure. npm and pnpm report different response structures and advisory records; a single package may have multiple distinct advisory identifiers. The bootstrap artifact (ID `16385177922`) contains the generated `pnpm-lock.yaml`; it does **not** contain the audit JSON. The full audit report was preserved by the PR Dependency Audit run as artifact `16383544528`, and the Mobile CI run also preserved a copy as artifact `16384183983`.

The CI dependency-audit workflow now uses pnpm audit JSON and records the command's exit code and advisory information. It does not discard the advisories or relabel the audit as clean.

## 5. CI and developer workflow changes

- Mobile CI installs the frozen pnpm lockfile, reports pnpm audit findings, typechecks, builds the API, runs workspace tests, and exports the web app.
- Dependency-audit CI uses the pnpm workspace lockfile and preserves the complete JSON report as an artifact.
- API JWT/authorization tests in the security integration workflow install the frozen workspace and run through pnpm. The Supabase RLS job remains separate.
- Workflow path filters include `pnpm-lock.yaml` and `pnpm-workspace.yaml`.
- The Windows launcher verifies Node.js 20.19+, bootstraps pnpm 12.27.0 globally only if pnpm is absent, rejects a different pnpm version, and always installs from the frozen lockfile before launching.
- The root README, mobile README, app README and deployment guide now document the pinned pnpm setup and workspace commands. EAS CLI remains a separate global CLI tool.

The one-time lockfile bootstrap workflow has removed itself after committing `pnpm-lock.yaml`; no persistent workflow with branch-write permissions is left behind.

## 6. Validation still required before merge/release

The CI checks above ran on Ubuntu. The following are not claimed as complete:

1. Run the updated `Launch-SMARTBIO-PRO.bat` on a real Windows machine.
2. Run EAS Android preview and production builds using this exact lockfile and the documented monorepo project directory.
3. Run an iOS simulator/device EAS build with the same lockfile.
4. Perform Android and iOS installation/launch smoke tests.
5. Review and triage all pnpm audit advisories. The 26 High records remain visible and unresolved by this migration itself.

A successful web export and Expo Doctor check are not substitutes for native builds or device validation.

## 7. Scientific boundary

This is a software dependency-management migration only. It does not validate Hb or bilirubin estimation, dataset admissibility, model performance, biomarker accuracy, or clinical safety. SMARTBIO_PRO remains a non-diagnostic research prototype.
