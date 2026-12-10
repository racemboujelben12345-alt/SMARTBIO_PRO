# SMARTBIO_PRO — Expo SDK Upgrade Compatibility Spike

**Date:** 2026-12-10  
**Purpose:** Isolated compatibility assessment for the mobile dependency audit.  
**Starting point:** `c30e8a5049559f0a057b5f9c1fe56d07d8ba2605` (PR #101 head).  
**Spike branch:** `security/expo-sdk55-compatibility-spike-20261210`

## 1. Scope and safety boundary

This branch is an assessment-only spike. The mobile/API package manifests, the repository's npm lockfile, app source, and native project files remain unchanged. The spike workflow itself has been extended with disposable CI-only package-manager experiments. SDK 55 manifests and lockfiles are generated only under the GitHub runner's temporary directory and are not committed to the repository. PR #101 and its dependency-audit remediation remain separate. No merge to `main` is authorized.

The immediate objective is to determine whether a coordinated, incremental Expo SDK upgrade is a safer long-term path than forcing incompatible transitive overrides for `postcss`, `image-size`, `tar`, and the Expo Router dependency chain.

## 2. Verified current mobile baseline

From `apps/mobile/package.json` and the audited root lockfile:

| Component | Current declaration / locked version |
|---|---:|
| Expo | `~54.0.0` / lockfile SDK 54 line |
| Expo Router | `~6.0.0` / `6.0.24` |
| React Native | `0.81.5` |
| React | `19.1.0` |
| React Native Web | `^0.21.0` |
| Metro | `0.83.3` |
| `@expo/cli` | `54.0.28` |
| `@expo/metro-config` | `54.0.17` |

Relevant locked transitive constraints:

- Metro `0.83.3` declares `image-size: ^1.0.2`; the audited fixed `image-size@2.0.3` is outside that major range.
- `@expo/metro-config@54.0.17` declares `postcss: ~8.4.32`.
- `@expo/cli@54.0.28` declares `tar: ^7.5.2`.
- `expo-router@6.0.24` declares `query-string: ^7.1.3`, which depends on `decode-uri-component: ^0.2.2`.

These are declared compatibility constraints, not proof that every package is reachable in a production runtime.

## 3. Candidate target: SDK 55 as the first incremental step

Expo's upgrade guide recommends upgrading SDK versions one at a time. Therefore this spike selects **SDK 55 as the first candidate**, rather than jumping from SDK 54 directly to SDK 58.

The official SDK 55 reference lists this coordinated baseline:

| Component | SDK 55 reference |
|---|---:|
| Expo SDK | 55 |
| React Native | 0.83 |
| React | 19.2.0 |
| React Native Web | 0.21.0 |
| Minimum Node.js | 20.19.x |
| Expo Router recommended | `~55.0.18` |

The SDK 55 package versions must be resolved by Expo's SDK-aware installer, not guessed or manually pinned package by package. The target versions above are a compatibility baseline, not a completed upgrade and not a claim that all six High findings are fixed by SDK 55.

### Why not jump directly to SDK 56 or later?

Expo SDK 56 changes Expo Router integration: application imports from external `@react-navigation/*` packages must be moved to Expo Router entry points. That is a further migration concern and should be handled only after SDK 55 is stable. Later SDKs introduce additional changes; avoid combining several SDK migrations into one unreviewable change.

## 4. Required pre-upgrade inventory

Before editing dependencies on this spike branch:

1. Search the **branch contents** for imports and APIs from `@react-navigation/*`, direct Metro APIs, custom Metro configuration, and Expo config plugins.
2. Inspect `apps/mobile/app.json`, app entry points, route layouts, typed-route usage, and any native `android/` or `ios/` directories.
3. Record Node/npm versions used by CI and confirm Node satisfies SDK 55's minimum.
4. Capture baseline outputs: `npm ci`, `npm audit --json`, workspace typecheck/tests, Expo Doctor, and web export.
5. Preserve the existing SDK 54 lockfile on the parent branch; do not use `npm audit fix` or `--force`.

The branch-local workflow scan searched the mobile source for direct `@react-navigation/*` imports and `expo-av` references and reported no direct matches. This is a targeted text scan, not proof against dynamically constructed imports or every possible navigation integration.

## 5. Controlled SDK 54 → 55 experiment

The first controlled upgrade was executed only in a disposable GitHub Actions workspace:

1. The runner copied the branch contents into its temporary directory.
2. Expo was updated to the SDK 55 release line and the SDK-aware Expo installer aligned Expo packages, React Native, React, Router, and native modules.
3. The original workspace tree was rebuilt from the generated SDK 55 manifests.
4. npm 11.21.3 with prefer-dedupe was assessed. Its installation completed, but Expo Doctor still detected repeated physical copies of native modules.
5. A separate temporary pnpm 12.27.0 workspace was created with nodeLinker set to hoisted. The project already allows the esbuild build script; the temporary pnpm workspace was configured to allow only that existing build script.
6. Expo Doctor, workspace typecheck, API build, API/mobile tests, and Expo web export were run against that pnpm workspace.
7. SDK 54 and SDK 55 npm audit snapshots and the generated temporary manifests/lockfiles were retained as short-lived workflow evidence.

No generated SDK 55 manifest or lockfile was copied back into the repository. The pnpm lockfile is evidence from the temporary workspace, not yet a repository lockfile.

## 6. Acceptance criteria

The SDK 55 candidate is acceptable for a package-manager migration proposal only if all are true:

- The app remains on a coherent SDK 55 / React Native 0.83 / React 19.2 dependency set.
- A generated pnpm lockfile can be installed from a clean workspace using pnpm install --frozen-lockfile.
- Expo Doctor reports no unresolved SDK compatibility issue on the chosen package-manager layout.
- Mobile and API typechecks pass.
- API build and API/mobile tests pass.
- Expo web export succeeds.
- Android/iOS native builds and device checks are completed before release; until then they remain explicitly unvalidated.
- API/Python/security workflows remain green.
- The audit report shows actual remaining findings; no advisory is marked remediated without evidence.
- The final dependency/lockfile diff is reviewed and no unrelated app behavior or API contract changes are included.

If any criterion fails, retain SDK 54. Do not merge this spike into PR #101 or main.

## 7. Current status — evidence from 10 December 2026

**The disposable SDK 55 experiment has now passed the full pnpm 12.27.0 / hoisted compatibility path, including a clean frozen-lockfile reinstall followed by the app checks. This is a positive, reproducible software-compatibility result in CI, not authorization to migrate the repository.**

Initial successful comparison — run #8: https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48502045656  
Frozen-lockfile reproducibility confirmation — run #10: https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48502850031  
Companion Python CI — run #10: https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48502849965

Observed results:

| Check | npm 11.21.3 layout | pnpm 12.27.0, hoisted |
|---|---:|---:|
| Install in disposable workspace | Passed | Passed |
| Native module tree | Multiple copies of expo-constants@55.0.17 | One version of expo-constants and one version of expo-font, including after frozen reinstall |
| Expo Doctor | 19/20; duplicate native module check failed | **20/20 passed**, again after frozen reinstall |
| Workspace typecheck | Not used as acceptance path | Passed |
| API build | Not used as acceptance path | Passed |
| API tests | Not used as acceptance path | 7/7 passed |
| Mobile tests | Not used as acceptance path | 7/7 passed |
| Expo web export | Not used as acceptance path | Passed, again after frozen reinstall |
| Python CI matrix | — | 6/6 jobs passed |

The npm Doctor failure was isolated to its dependency layout: it placed multiple physical copies of expo-constants@55.0.17 under the mobile app, Expo, and Expo Asset. pnpm hoisted produced a single resolved version for both expo-constants and expo-font, and Expo Doctor reported no issues. Run #10 repeated the pnpm path, removed `node_modules` from the temporary workspace, and ran `pnpm install --frozen-lockfile`; pnpm reported that the lockfile was up to date and skipped resolution, then confirmed one version of each native module. Expo Doctor remained 20/20 and the application checks passed after that reinstall. The experiment did not force dependency versions or use legacy-peer-deps.

The SDK 55 npm audit snapshot reports 26 findings (20 Moderate, 6 High, 0 Critical), compared with 29 in the SDK 54 baseline snapshot (23 Moderate, 6 High, 0 Critical). This is a three-finding numerical decrease in the experimental snapshot only; it is not proof that all vulnerabilities are fixed or non-exploitable.

Run #10's clean frozen reinstall restored 762 packages with no lockfile resolution step (`Lockfile is up to date, resolution step is skipped`); the post-reinstall tree still reported one version of `expo-constants` and one version of `expo-font`. Expo Doctor passed 20/20. The post-reinstall workspace typecheck, API build, API tests (7/7), mobile tests (7/7), and Expo web export all passed. The companion Python CI matrix passed 6/6 jobs.

The runs did not perform Android/iOS native builds, physical-device validation, or production release checks. The generated pnpm lockfile is still temporary. The frozen-lockfile reproducibility gate is now **passed**, but a separate review and explicit approval are still required before proposing any repository package-manager migration.

Run #8 evidence artifact (expires 24 December 2026): https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48502045656/artifacts/16380931335  
Run #10 evidence artifact (expires 24 December 2026): https://github.com/racemboujelben12345-alt/SMARTBIO_PRO/actions/runs/48502850031/artifacts/16380997507

The assessment has not changed apps/mobile/package.json, apps/api/package.json, the committed npm lockfile, or application source. The SDK 54 baseline remains intact.

## 8. Official references

- Expo — [Upgrade Expo SDK](https://docs.expo.dev/workflow/upgrading-expo-sdk-walkthrough/) (recommends incremental SDK upgrades and SDK-aware dependency alignment).
- Expo — [SDK 55 reference](https://docs.expo.dev/versions/v55.0.0/) (React Native, React, Node compatibility baseline).
- Expo — [Expo Router SDK 55 reference](https://docs.expo.dev/versions/v55.0.0/sdk/router/) (recommended Router version).
- Expo — [SDK 55 → 56 Router migration](https://docs.expo.dev/router/migrate/sdk-55-to-56/) (later migration consideration; not part of this SDK 55 spike).
- Expo — [Native project upgrade helper](https://docs.expo.dev/bare/upgrade/) (native project diffs by SDK).
