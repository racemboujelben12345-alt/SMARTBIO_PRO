# SMARTBIO_PRO — Expo SDK Upgrade Compatibility Spike

**Date:** 2026-12-10  
**Purpose:** Isolated compatibility assessment for the mobile dependency audit.  
**Starting point:** `c30e8a5049559f0a057b5f9c1fe56d07d8ba2605` (PR #101 head).  
**Spike branch:** `security/expo-sdk55-compatibility-spike-20261210`

## 1. Scope and safety boundary

This branch is an assessment-only spike. It does **not** change mobile/API package manifests, the lockfile, app source, native project files, or CI workflows. PR #101 and its dependency-audit remediation remain separate. No merge to `main` is authorized.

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

A previous GitHub code search did not return `@react-navigation` matches, but that search used the repository default branch and is **not** sufficient to certify the current feature branch has no such imports. A branch-local source scan is still required.

## 5. Controlled SDK 54 → 55 experiment

Only after the inventory is complete, perform the following as a single isolated dependency migration:

1. Update the Expo package to the SDK 55 release line.
2. Run the Expo-documented SDK-aware dependency alignment (for example, `npx expo install --fix`) to resolve compatible Expo packages, React Native, React, Router, and native modules.
3. Regenerate `package-lock.json` with the repository's supported npm version. Never hand-edit lockfile package entries.
4. Run `npx expo-doctor` and resolve compatibility warnings relevant to SDK 55.
5. Run clean `npm ci`, workspace typecheck, mobile tests, API tests/build, Expo web export, and the full CI matrix.
6. Re-run `npm audit --json` and compare advisory IDs, package paths, severities, and fixed versions with the pre-upgrade report.
7. Review the complete manifest and lockfile diff for unrelated churn.

If native Android/iOS directories are committed, review the official Native Project Upgrade Helper diffs and apply only the relevant SDK 54 → 55 changes. If the app uses Continuous Native Generation, follow Expo's CNG guidance rather than deleting or rewriting native folders without first confirming their role.

## 6. Acceptance criteria

The SDK 55 experiment is acceptable only if all are true:

- The app remains on a coherent SDK 55 / React Native 0.83 / React 19.2 dependency set.
- `npm ci` succeeds from the committed lockfile.
- Expo Doctor reports no unresolved SDK compatibility issue.
- Mobile typecheck and tests pass.
- Web export succeeds.
- Android build/configuration checks available in CI pass; unavailable platform checks are explicitly recorded as not run.
- API/Python/security workflows remain green.
- The audit report shows the actual remaining findings; no advisory is marked remediated without evidence.
- No unrelated app behavior or API contract changes are included.

If any criterion fails, revert the experiment commit(s) on this branch and retain SDK 54. Do not merge this spike into PR #101 or `main`.

## 7. Current status

**Assessment branch created; dependency migration not yet applied.**

No npm install, lockfile regeneration, package override, source migration, native project edit, or build has been performed in this spike. A GitHub file-edit operation cannot run `npm ci`, Expo Doctor, Metro bundling, or platform builds; those checks must execute in a real repository runtime before a dependency upgrade can be claimed as validated.

## 8. Official references

- Expo — [Upgrade Expo SDK](https://docs.expo.dev/workflow/upgrading-expo-sdk-walkthrough/) (recommends incremental SDK upgrades and SDK-aware dependency alignment).
- Expo — [SDK 55 reference](https://docs.expo.dev/versions/v55.0.0/) (React Native, React, Node compatibility baseline).
- Expo — [Expo Router SDK 55 reference](https://docs.expo.dev/versions/v55.0.0/sdk/router/) (recommended Router version).
- Expo — [SDK 55 → 56 Router migration](https://docs.expo.dev/router/migrate/sdk-55-to-56/) (later migration consideration; not part of this SDK 55 spike).
- Expo — [Native project upgrade helper](https://docs.expo.dev/bare/upgrade/) (native project diffs by SDK).
