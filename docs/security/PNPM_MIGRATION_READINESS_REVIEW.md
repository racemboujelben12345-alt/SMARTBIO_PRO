# SMARTBIO_PRO — pnpm Package Manager Migration Readiness Review

**Date:** 2026-12-10  
**Review branch:** `security/pnpm-migration-readiness-20261210`  
**Assessment source:** `security/expo-sdk55-compatibility-spike-20261210`  
**Latest compatibility commit:** `afa4cdefd9b382f02abfdbadd1f4cc6cd517a5a0`  
**Scope:** Assessment only. No package-manager migration is implemented by this review.

## 1. Executive decision

**Result: pnpm is a technically viable candidate for a dedicated, isolated migration change, but the repository has not been migrated.**

A disposable CI workspace using pnpm 12.27.0 and `nodeLinker: hoisted` passed the application software checks against both:

- The unchanged Expo SDK 54 baseline.
- A temporary Expo SDK 55 candidate generated only in a disposable runner workspace.

The clean `--frozen-lockfile` reinstalls passed, Expo Doctor passed for both SDK lines, direct pnpm workspace commands passed, and the Python CI matrix stayed green.

This is evidence of package-manager compatibility in the tested Linux CI environment. It is **not** evidence of Android/iOS native build readiness, physical-device operation, production release readiness, scientific validity, or clinical performance.

No app/API manifest, committed npm lockfile, application source, native project, or `main` branch was changed by the compatibility experiments. No migration PR was opened.

## 2. Reproducible compatibility evidence

### SDK 54 — current repository baseline

Run #13: https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48506157163

In a disposable workspace copied from the current repository baseline:

- pnpm 12.27.0 installed the root `apps/*` workspace using `nodeLinker: hoisted`.
- A clean reinstall after deleting `node_modules` passed with `pnpm install --frozen-lockfile`.
- pnpm audit JSON was emitted and parsed successfully. The command returned exit code 1 because advisories were present; this is an audit finding state, not an installation failure.
- Expo Doctor: **18/18 checks passed**.
- API typecheck and mobile typecheck: passed using direct `pnpm --filter` commands.
- API build: passed.
- API tests: **7/7 passed**.
- Mobile tests: **7/7 passed**.
- Expo Web export: passed.

The SDK 54 npm audit baseline in the same run was 29 findings (23 Moderate, 6 High, 0 Critical). The pnpm audit JSON reported 11 Moderate and 26 High advisories in its own response format. These figures are **not directly comparable**: pnpm's audit output uses a different advisory response structure and identifier/source path. Do not interpret the difference as an increase or decrease in unique vulnerabilities.

### SDK 55 — disposable candidate

The same workflow then upgraded only a temporary copy to SDK 55 and repeated the pnpm checks.

- pnpm install and clean `--frozen-lockfile` reinstall: passed.
- Dependency tree: one resolved version of `expo-constants` and one of `expo-font`.
- Expo Doctor: **20/20 checks passed**.
- SDK versions printed by the runner: Expo `~55.0.0`, Expo Router `~55.0.18`, React Native `0.83.10`, React `19.2.0`.
- API and mobile typechecks: passed through direct `pnpm --filter` commands.
- API build: passed.
- API tests: **7/7 passed**.
- Mobile tests: **7/7 passed**.
- Expo Web export: passed.

The SDK 55 npm audit snapshot reported 26 findings (20 Moderate, 6 High, 0 Critical), compared with the SDK 54 npm audit baseline of 29 (23 Moderate, 6 High, 0 Critical). This is a numerical difference between two npm snapshots, not proof that every vulnerability was fixed or is non-exploitable.

### Python CI

Companion run #13: https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48506157148

**6/6 jobs passed**: Python 3.10, 3.11, 3.12, 3.13, 3.14 on Ubuntu, and Python 3.14 on Windows.

### Evidence artifact

Run #13 artifact: https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48506157163/artifacts/16384805897  
Artifact name: `expo-sdk55-compatibility-evidence`  
Expiry: 2026-12-24.

The artifact includes temporary package/lockfile evidence and audit output. It is CI evidence only; it is not a repository pnpm lockfile.

## 3. Current repository migration surface

The following files were inspected on the assessment branch. They remain on the npm setup.

| Area | Current state | Required migration work |
|---|---|---|
| Root workspace | `package.json` declares npm workspaces `apps/*` | Add and test root `pnpm-workspace.yaml` |
| Package manager pin | No `packageManager` field | Pin the tested pnpm release, e.g. `pnpm@12.27.0`, and verify local/CI/Corepack behavior |
| Root scripts | Use `npm run --workspace` and `npm run --workspaces` | Replace with explicit `pnpm --filter` scripts and test every command |
| Root lockfile | Committed `package-lock.json`, lockfileVersion 3 | Generate and review a pnpm lockfile; remove the npm lock only as part of an approved, complete migration |
| Install-script policy | Root uses npm `allowScripts` for `esbuild@0.28.2` | Translate to the pnpm 12 `allowBuilds` policy; allow only the required build script |
| Mobile CI | `mobile.yml` uses npm install/audit/workspace commands | Update installer, audit parsing, workspace commands, caching, and path filters |
| Dependency audit CI | `dependency-audit.yml` uses `npm ci` and `npm audit` | Update to frozen pnpm install and pnpm audit JSON parsing; preserve advisory evidence |
| Security integration CI | API job uses npm workspace install/test commands | Update the API-only install/test path and verify the separate Supabase RLS job remains unchanged |
| Windows launcher | `Launch-SMARTBIO-PRO.bat` installs/builds/starts with npm | Update package-manager bootstrap, install, build, and start commands; test on Windows |
| Documentation | README, mobile README, app README and deployment guide say npm | Update install/run/build instructions consistently |
| Node requirement | Root manifest says Node `>=20.19.0`; README.md says Node 20.18+ | Align all published requirements with the tested project minimum |
| EAS config | `apps/mobile/eas.json` exists; app source is under `apps/mobile` | Verify Android and iOS cloud builds with the exact monorepo lockfile placement and EAS working directory |

The current Git tree does not contain committed `apps/mobile/android` or `apps/mobile/ios` directories. This review therefore does not treat native builds as already covered.

## 4. Required contents of a future migration PR

A separate migration PR should be based on the current SDK 54 branch and should not include the Expo SDK 55 upgrade. Keeping package-manager and Expo SDK changes separate makes failures easier to attribute and review.

1. **Workspace and version pin**
   - Add root `pnpm-workspace.yaml` with `apps/*`.
   - Start from the tested `nodeLinker: hoisted` layout.
   - Add `allowBuilds` only for dependencies whose install scripts are required and verified.
   - Pin the exact pnpm version in root `package.json` using `packageManager`; test the chosen Corepack/bootstrap path on Node 22 and Windows.
   - Generate the pnpm lockfile with pnpm itself and commit it only after reviewing the complete dependency diff.

2. **Root scripts**
   - Replace npm workspace invocations with explicit `pnpm --filter @smartbio/api` and `pnpm --filter @smartbio/mobile` commands.
   - Exercise development, API start/build, web export, Android EAS preview/production commands, typechecks and tests from the documented working directory.
   - Do not rely on a successful install as proof that all package scripts are package-manager neutral.

3. **GitHub Actions**
   - Switch Node setup caching and install steps to pnpm and the committed pnpm lockfile.
   - Use a frozen install in CI.
   - Update workflow path filters to include `pnpm-lock.yaml` and `pnpm-workspace.yaml`; remove npm-lock filters only when the npm lock is actually retired.
   - Update mobile, dependency-audit and API security jobs.
   - Keep the Python CI workflow independent and unchanged unless a separate reason is established.

4. **Audit handling**
   - Parse pnpm's `--json` output using its actual `advisories` and `metadata` structure.
   - Preserve package name, severity, direct/transitive status where available, advisory identifiers, affected range, and fix information.
   - Do not compare raw npm and pnpm finding totals as if they were the same data source or deduplicated unit.
   - Keep any audit command's nonzero exit status visible and explain it; do not hide findings by converting the report into a false green gate.

5. **Developer onboarding**
   - Update all root and mobile READMEs, deployment guidance and `Launch-SMARTBIO-PRO.bat`.
   - Include a pinned package-manager setup path for new Windows users and a clean-install recovery procedure.
   - Test the Windows launcher on a real Windows environment after the change, not only in Ubuntu CI.

6. **EAS / native validation**
   - Confirm EAS detects the monorepo workspace and pnpm lockfile from the actual `apps/mobile` project directory.
   - Run Android preview and iOS simulator/device cloud builds with the pinned pnpm version.
   - Perform installation/launch smoke tests on Android and iOS devices before a production release decision.
   - Record the exact EAS profile, build IDs, SDK, package manager, and lockfile hash.

## 5. Risks and controls

### Hoisted dependency layout

The tested hoisted layout passed Expo Doctor and the application checks. However, hoisting can make undeclared dependencies appear available because another workspace package has placed them at a shared level. That can conceal missing dependency declarations and make the dependency graph more fragile.

Control: retain hoisted only as the initial compatibility choice, then separately run a diagnostic isolated-linker trial to expose phantom dependencies. Do not switch the production layout based on theory alone; test it against Expo modules and native packages.

### Duplicate native modules

The original npm 11 SDK 55 layout failed Expo Doctor's duplicate native module check. The pnpm hoisted tree resolved one version of `expo-constants` and one of `expo-font`, and Expo Doctor passed. Preserve a dependency-tree check in CI to detect duplicate React Native / Expo native modules.

### Audit reporting

The pnpm audit report is structurally different from npm audit. The security workflow must be updated and its parser tested against known JSON output. Keep all advisory findings visible; a successful parse does not mean the audit is clean.

### Native/EAS gap

No Android/iOS native build, physical-device validation, or production release check was performed by these runs. Web export success is not a substitute for native builds.

## 6. Out of scope / unchanged

- No change to `apps/mobile/package.json`, `apps/api/package.json`, the committed npm lockfile, app source, Expo config, EAS config, or native project files.
- No committed `pnpm-workspace.yaml` or `pnpm-lock.yaml`.
- No `packageManager` field added.
- No dependency override or forced resolution.
- No merge, retargeting, ready-for-review change, or modification to `main`.
- PR #99, #100 and #101 remain separate Draft PRs.
- These software checks do not validate the scientific pipeline, biomarker estimates, datasets, or any clinical claim.

## 7. Recommended next decision

The evidence supports preparing a **dedicated SDK 54 → pnpm migration PR** for review, with the checklist in section 4 treated as mandatory acceptance criteria. It should remain separate from the SDK 55 upgrade and must not be merged until CI, Windows onboarding, audit parsing, EAS builds, and native smoke tests are reviewed.

This readiness review itself does not create that migration PR or apply any migration.

## 8. References

- Expo — [Work with monorepos](https://docs.expo.dev/guides/monorepos/): workspace detection, pnpm support, Metro behavior, duplicate native dependency considerations and hoisting trade-offs.
- Expo — [Create Expo apps / pnpm](https://docs.expo.dev/more/create-expo/): pnpm `nodeLinker` behavior, SDK 54 isolated install support, and Expo Build recognition of a pnpm lockfile.
- Expo — [Build with monorepos](https://docs.expo.dev/build-reference/build-with-monorepos/): EAS CLI working directory and project configuration placement.
- Node.js — [Corepack documentation](https://github.com/nodejs/node/blob/main/deps/corepack/README.md): package-manager pinning with the `packageManager` field and Corepack behavior.
- pnpm — [pnpm audit](https://pnpm.io/cli/audit): JSON output and advisory-reporting behavior.
