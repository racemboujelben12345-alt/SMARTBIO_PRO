# SMARTBIO_PRO — npm Dependency Remediation Plan

**Date:** 2026-12-10  
**Scope:** Read-only assessment of the lockfile audit reported by PR #101.  
**Current branch head at this review:** `613d9218c21cffd14aa9b7354ec4645cf30d5fff` (`security/dependency-audit-20261210`).

## 1. Current audit baseline

Initial successful audit (before the first remediation) reported **30 vulnerable package findings**: 7 High, 23 Moderate, 0 Critical.

After removing the unused direct API dependency `zod` and its lockfile entry, the audit on commit `503bc70038ad79d34013032128598014c207bf7a` completed successfully and reported **29 findings**: 6 High, 23 Moderate, 0 Critical. The six remaining High entries are `decode-uri-component`, `expo-router`, `image-size`, `postcss`, `query-string`, and `tar`.

These are npm audit package-level findings, not independent proof of exploitable application vulnerabilities. The audit includes direct and transitive packages and does not by itself establish runtime reachability or exploitability in SMARTBIO_PRO.

### High findings

| Package | Locked version | Dependency status / path | Initial assessment |
|---|---:|---|---|
| `zod` | 3.25.76 (removed) | Previously direct dependency of `apps/api`; no Zod imports or schema usage found in the API source/test files reviewed. | **Remediated by removal** from `apps/api/package.json` and `package-lock.json`; verify with the passing post-change audit and CI. No Zod 4 migration required. |
| `expo-router` | 6.0.24 | Direct dependency of `apps/mobile` | High priority; fix suggestion from npm points to 58.0.35, far outside the current Expo SDK 54 line. Do not apply blindly. |
| `decode-uri-component` | 0.2.2 | Transitive through `query-string` → `expo-router` | High DoS advisory; parent dependency range constrains a simple override. |
| `query-string` | 7.1.3 | Transitive through `expo-router` | Carries the vulnerable decoder; requires an Expo Router-compatible resolution. |
| `image-size` | 1.2.1 | Transitive through Metro | High DoS advisories in image parsers; evaluate an override only against Metro compatibility. |
| `postcss` | 8.4.49 | Transitive through `@expo/metro-config` | High source-map/path disclosure advisories; current Expo Metro range is `~8.4.32`, so a forced bump needs explicit compatibility tests. |
| `tar` | 7.5.24 | Transitive through `@expo/cli` | Multiple archive extraction and resource-exhaustion advisories; do not force a major update without Expo CLI compatibility checks. |

The audit also reports Moderate findings involving Expo CLI/config packages, React Native codegen and CLI packages, Babel/Jest test tooling, `glob`, `minimatch`, `rimraf`, `css-select`, `css-what`, `react-native-svg`, and related transitive dependencies.

## 2. Compatibility constraints

The mobile workspace currently declares Expo SDK **54** (`expo ~54.0.0`), Expo Router **6** (`~6.0.0`), and React Native **0.81.5**. These versions form a coordinated SDK toolchain.

Therefore:

- Do not accept npm's suggested Expo 52.0.49 or React Native 0.89.0 as automatic fixes; they are not a safe drop-in update for this SDK 54 application.
- Do not jump Expo Router from 6.x to 58.x solely to satisfy the audit's generic fix suggestion.
- Treat `zod` 3 → 4 as a deliberate migration, not a patch update.
- Avoid `npm audit fix --force` and broad dependency refreshes.

## 3. Recommended remediation sequence

### Phase A — Zod (direct API dependency) — completed

The API source and tests were searched for Zod imports and usage. No Zod usage was found in the reviewed API code. The unused direct dependency was therefore removed from `apps/api/package.json` and the root `package-lock.json` in isolated commits (`8bc1aa4` and `503bc70`). No Zod 4 migration was necessary.

**Acceptance evidence:** the post-change audit no longer reports Zod, and the full Python, mobile, JWT/authorization, and Supabase RLS CI workflows passed on branch head `613d9218`. This confirms the repository checks for this change; it does not establish runtime exploitability of the removed dependency.

### Phase B — Expo / Metro build-tool transitive findings

1. Confirm the supported patch versions for the existing Expo SDK 54 release line.
2. Inspect the dependency paths for `postcss`, `image-size`, `tar`, `query-string`, and `decode-uri-component`.
3. Prefer an upstream Expo-compatible patch release where available.
4. Consider a narrowly scoped npm override only when the parent's declared range and package compatibility permit it.
5. Validate with clean `npm ci`, Expo dependency checks, mobile typecheck, web export, and Android configuration/build checks where available.

**Acceptance:** lockfile audit improves without changing the Expo SDK major, React Native major, or Router major; mobile/web build checks pass.

### Phase C — Moderate findings

1. Group the findings by common parent package rather than patching each transitive leaf independently.
2. Prioritize `react-native-svg` / `css-select` / `css-what` and the Expo/React Native toolchain packages.
3. Resolve Babel/Jest and test-exclude findings through compatible parent updates.
4. Re-run the audit and compare the before/after package tree.

**Acceptance:** no unrelated dependency churn, no unexplained new advisories, and the existing CI matrix passes.

## 4. Required validation after each remediation change

- `npm ci` from the committed lockfile.
- `npm audit --json` with before/after counts and package paths retained.
- API: typecheck, build, and tests.
- Mobile: typecheck and tests.
- Expo SDK compatibility check.
- Web export / bundling check.
- Existing Python CI matrix and security/RLS integration tests.
- Review the lockfile diff to ensure only intended dependency resolutions changed.

## 5. Guardrails and current status

- Zod's unused direct dependency and lockfile entry have been removed. The post-change npm audit reports one fewer High finding (6 High remain).
- This document is a remediation plan for the remaining findings; the audit reduction is not evidence that the remaining vulnerabilities are fixed.
- No version upgrade, forced override, `npm audit fix`, or `npm audit fix --force` was run.
- No production database, production secrets, or patient data were used.
- PR #101 remains Draft and unmerged. PRs #99 and #100 remain parent PRs in the existing stack.
- Any dependency remediation must be isolated, tested, and reviewed before a PR is marked ready. No merge to `main` is authorized by this plan.


## 6. Follow-up CI reliability and compatibility review

### Supabase RLS workflow setup

The RLS job initially failed before running pgTAP because `supabase/setup-cli@v1` with `version: latest` attempted an unauthenticated GitHub release lookup and hit the API rate limit. This was an environment/bootstrap failure, not a failed RLS assertion.

The workflow is now pinned to `supabase/setup-cli@v3` with Supabase CLI `2.122.1`, an exact v2 stable release, to avoid floating-version resolution and the Supabase CLI v3 behavioral migration. The cleanup step now runs only if CLI setup succeeded. The corrected workflow passed on branch head `613d9218`: both pgTAP files passed, with **28 assertions total** (the existing `research_sessions` isolation suite plus the `user_profiles` isolation suite). The JWT/authorization test job also passed.

### Remaining package compatibility findings

- **PostCSS:** the installed `@expo/metro-config@54.0.17` declares `postcss: ~8.4.32`, which excludes patched 8.5.x releases. Expo's newer SDK branch has widened this dependency to 8.5.x, but this does not establish that an override is validated for SDK 54. Candidate: a root override to a patched 8.5.x release, only after lockfile regeneration and full mobile bundling/typecheck tests.
- **image-size:** Metro `0.83.3` declares `image-size: ^1.0.2`; patched `image-size@2.0.3` is outside that major range. Do not force a major override without confirming Metro API compatibility and testing a complete Expo export.
- **tar:** `@expo/cli@54.0.28` declares `tar: ^7.5.2`; the audit's patched range requires a newer 8.x release. This is a major-version boundary and must not be overridden blindly.
- **expo-router / query-string:** `expo-router@6.0.24` depends on `query-string@^7.1.3`, which in turn depends on `decode-uri-component@^0.2.2`. The audit's generic fix jumps to Expo Router 58, which is not compatible with the project's Expo SDK 54 baseline. Investigate a narrowly scoped transitive override only after verifying API compatibility and regenerating the lockfile.

No changes to these four dependency chains have been applied in this stage. Regenerate the lockfile with npm rather than hand-editing dependency metadata.


## 7. Verification snapshot — 2026-12-10

On branch head `613d9218c21cffd14aa9b7354ec4645cf30d5fff`, all four pull-request workflows completed successfully:

- SmartBio CI: 6/6 Python matrix jobs passed (Python 3.10–3.14 across the configured Ubuntu/Windows runners).
- SMARTBIO Mobile CI: passed.
- SmartBio Security Integration: JWT/authorization passed; Supabase RLS pgTAP passed (2 files, 28 assertions).
- SMARTBIO Dependency Audit workflow: passed as a reporting workflow. Its `npm audit` command returned exit code 1 because findings remain; the workflow intentionally records the report without treating the findings as a workflow execution failure.

Latest audit totals: **29 package findings** — 23 Moderate, 6 High, 0 Critical. The removed `zod` finding is absent. Remaining High package entries: `decode-uri-component`, `expo-router`, `image-size`, `postcss`, `query-string`, and `tar`.

No further dependency override has been applied. The current Metro lock entry `metro@0.83.3` declares `image-size: ^1.0.2`, while the patched `image-size@2.0.3` is outside that declared major range. A forced override is therefore deferred pending a compatibility test that can regenerate and validate the lockfile. The same conservative rule applies to `postcss` and `tar`: no hand-edited lockfile and no forced major override.

PR #101 remains Draft/open/unmerged; PRs #99 and #100 remain open in the existing stack. No changes were made to `main` or production systems.
