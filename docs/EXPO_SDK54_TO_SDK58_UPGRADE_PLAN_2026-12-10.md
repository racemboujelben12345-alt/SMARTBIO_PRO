# Expo SDK 54 → SDK 58 Upgrade Plan

**Assessment date:** 2026-12-10  
**Repository baseline:** `main` at `2f2c0aaddcc6a3aad7ad78b68b74860cb8dc5d53`  
**Status:** Planning and compatibility assessment only. No runtime dependencies or application code are changed by this plan.

## 1. Executive recommendation

Upgrade the mobile workspace incrementally through **SDK 55 → SDK 56 → SDK 57 → SDK 58**, with a separate branch and validation cycle for each SDK hop. Do not jump directly from SDK 54 to SDK 58, and do not install React Native 0.89 independently of an Expo SDK that explicitly targets it.

As of 2026-12-10, Expo SDK 58 is the latest stable Expo SDK (released 2026-10-15). It targets React Native 0.88 and React 19.3.0. React Native 0.89 was released on 2026-12-09, but the React Native release notes identify Expo SDK 59 as its Expo integration path; do not mix RN 0.89 into SDK 58.

Expo's SDK maintenance guidance said SDK 54 would receive critical fixes until the next SDK release in the September/October 2026 window. That window has passed. This makes a supported SDK upgrade a priority, but does not justify an untested dependency override.

## 2. Current repository baseline

| Component | Current repository state |
|---|---|
| Expo | `~54.0.0` (lockfile resolves `54.0.38`) |
| React Native | `0.81.5` |
| React / React DOM | `19.1.0` |
| Expo Router | `~6.0.0` (lockfile resolves `6.0.24`) |
| Node engine in root `package.json` | `>=20.19.0` |
| Node used by mobile / dependency / security CI | `22.14.0` |
| Package manager | pnpm `12.27.0` |
| Mobile native project layout | No committed `ios/` or `android/` directory was found in the mobile workspace listing; the app appears to use Expo prebuild / Continuous Native Generation (CNG). |
| App configuration | New Architecture enabled; Expo Router, Camera, Secure Store and Web Browser plugins; web output explicitly set to `single`. |

The mobile app uses Expo Router's file-based layout with a root `Stack`, a tab navigator, `usePathname` / `useRouter` auth redirection, and an HTML wrapper. These are priority regression-test surfaces during the Router upgrade.

## 3. Supported framework path

The Expo SDK reference maps each SDK to one React Native and React version. Use the Expo-published versions as the source of truth at each hop.

| Target SDK | React Native target | React target | Node.js minimum shown by Expo |
|---|---:|---:|---|
| SDK 54 (current) | 0.81 | 19.1.0 | 20.19.x |
| SDK 55 | 0.83 | 19.2.0 | 20.19.x |
| SDK 56 | 0.85 | 19.2.3 | 20.19.x |
| SDK 57 | 0.86 | 19.2.3 | 22.13.x |
| SDK 58 (final target) | 0.88 | 19.3.0 | 22.13.x |

### SDK 58 package alignment reference

The following are the Expo repository's SDK 58 bundled-native-module version ranges for packages already used by this app. They are an alignment reference, not instructions to edit the lockfile by hand.

| Package | Current declared range / version | SDK 58 reference |
|---|---:|---:|
| `expo` | `~54.0.0` | `~58.0.0` |
| `expo-camera` | `~17.0.0` | `~58.0.14` |
| `expo-constants` | `~18.0.0` | `~58.0.16` |
| `expo-linear-gradient` | `~15.0.0` | `~58.0.4` |
| `expo-linking` | `~8.0.0` | `~58.0.17` |
| `expo-router` | `~6.0.0` | `~58.0.35` |
| `expo-secure-store` | `~15.0.8` | `~58.0.4` |
| `expo-status-bar` | `~3.0.0` | `~58.0.6` |
| `expo-web-browser` | `~15.0.11` | `~58.1.0` |
| `react-native-gesture-handler` | `~2.28.0` | `~3.3.0` |
| `react-native-safe-area-context` | `~5.6.0` | `~5.11.1` |
| `react-native-screens` | `~4.16.0` | `~4.31.0` |
| `react-native-svg` | `15.12.1` | `15.16.0` |

The app also has `lucide-react-native`, Supabase JS, TypeScript, and API workspace packages. Their compatibility must be verified independently; they are not assigned speculative target versions in this plan.

## 4. Compatibility findings and risks

### A. Node.js engine declaration

SDK 58 tooling requires Node.js **22.13 or newer on the 22.x line** (or 24.3+ on the 24.x line). The CI workflows already use Node 22.14.0, so the CI runtime is above the minimum. The root `package.json` still advertises `>=20.19.0`, which would allow unsupported Node 20 installations for an SDK 58 application.

**Required in the SDK 57/58 migration:** change the root Node engine floor to `>=22.13.0` and keep CI on Node 22.14.0 or a later supported 22.x release. Do not raise to Node 24 without a separate compatibility reason.

### B. Expo Router migration

SDK 58 updates Expo Router to the SDK 58 package line and changes parts of the navigation core. The release notes call out deterministic navigation state and route keys, changes to navigation dispatch timing, and removal of much of the forked React Navigation API surface. The app's current root stack, tab layout, auth redirects, deep links, and HTML/static web output must be exercised.

SDK 58 also changes `expo-linking` parsing so query values are no longer decoded twice. Include callback URLs and percent-encoded query values in regression tests.

### C. React Native API and TypeScript compatibility

React Native 0.87, included in the SDK 58 transition, makes the Strict TypeScript API the default. Deep imports from `react-native/Libraries/*` become type errors, and some ref types change. The release notes also list removals including `InteractionManager`, the root `Touchable` export, `NativeMethods` types, and the `Modal` `animated` prop.

A repository code search on the default branch did not surface uses of the named deep imports or removed APIs. Treat that as a preliminary screen, not proof: the typecheck and tests at each SDK hop remain mandatory.

### D. iOS 27 / native generation

SDK 58 is built for iOS 27 and adopts the UIKit scene-based lifecycle. Because the repository currently appears to use CNG and has no committed native iOS project, prefer Expo's supported prebuild regeneration instead of hand-editing generated native files. Any future custom native files or config plugins must be reviewed before this step.

Native iOS build validation requires an Xcode 27-capable build environment. A JavaScript web export cannot validate this native lifecycle.

### E. Android release builds

SDK 58's Android app template enables R8 minification by default for release builds. Verify the release/preview build and check libraries that may rely on reflection or generated/native registration. Include camera permissions and camera capture, Secure Store, login/session restoration, and network requests in device-level smoke tests.

### F. Web output and environment behavior

The app explicitly configures `web.output: "single"`; preserve the intended single-page static export unless the product intentionally changes its hosting model. SDK 58 changes Expo CLI's `NODE_ENV` behavior: the CLI sets it according to the command and overrides other values. The currently inspected mobile EAS profiles use `APP_VARIANT`; no `NODE_ENV` usage was found in the default-branch code search. Still verify development, preview, production, and web-export environment selection.

### G. Security remediation

An SDK upgrade may update transitive packages currently appearing in the audit (including Metro / image parsing / globbing / archive tooling), but **do not assume it fixes any advisory** until the actual lockfile is audited. Compare advisory IDs, affected versions, paths, and severity after each hop. Do not add broad overrides to force major versions.

PR #103 (scoped PostCSS override) is a separate open PR and is not included in the current `main` baseline. Keep it separate; do not assume its change has merged or silently mix it into an SDK migration branch.

## 5. Execution sequence

Each phase must be a separate branch / pull request based on the preceding validated SDK state.

1. **Baseline capture (SDK 54):** record frozen-install result, Expo Doctor output, `expo install --check`, typechecks, tests, API build, web export, and full dependency audit. Save the audit JSON as CI evidence.
2. **SDK 55 hop:** update the Expo package to SDK 55, align Expo-managed packages with the SDK 55 compatibility map using Expo's installer, regenerate the pnpm lockfile, and run all applicable checks.
3. **SDK 56 hop:** repeat from the validated SDK 55 branch; explicitly check the Hermes / animation regression notes even though Reanimated and Worklets are not currently direct mobile dependencies.
4. **SDK 57 hop:** repeat from SDK 56; use a patched SDK 57 release (not the initial 57.0.0 release) and revalidate navigation, animation/gesture packages, and build tooling.
5. **SDK 58 hop:** repeat from SDK 57; align React 19.3, React Native 0.88, Expo modules, and gesture/screen packages; raise the Node engine floor; address Router / RN API changes; verify iOS 27 and Android release behavior.
6. **Security comparison:** after every hop, run the full pnpm audit and compare advisory IDs and dependency paths against the prior hop. Remove an override only after proving it is no longer required; keep scoped overrides only when the relevant upstream range still blocks a patched version and runtime tests justify the override.
7. **Review and merge:** keep each SDK hop isolated and unmerged until all CI checks pass and the diff is reviewed. Do not merge automatically.

## 6. Required validation gates for every hop

- `pnpm install --frozen-lockfile` from a clean checkout.
- `npx expo install --check` (or the equivalent Expo CLI command supported by the current SDK).
- `npx expo-doctor` with all actionable compatibility warnings resolved or documented.
- API and mobile TypeScript checks.
- API and mobile unit / integration test suites.
- API production build.
- Mobile web export with the explicit `single` output mode.
- Full pnpm dependency audit; retain the JSON report and compare advisory IDs and severity.
- Android preview/release build, followed by a smoke test for authentication, camera capture, Secure Store, and navigation.
- iOS simulator/device or EAS iOS build using the SDK 58-compatible Xcode environment; verify app launch and scene lifecycle.
- Manual route checks for sign-in, sign-out, auth callback, tab navigation, refresh/deep-link entry, and percent-encoded query parameters.

**Pass criteria:** frozen lockfile install succeeds; Expo Doctor reports no unresolved SDK mismatch; typechecks/tests/build/export succeed; Android/iOS build checks complete or an explicit native-validation limitation is recorded; all remaining advisories are documented by ID and dependency path. A smaller advisory count alone is not a pass criterion.

## 7. Scope boundaries

This plan does not change Python research pipelines, datasets, model logic, scientific benchmarks, or clinical claims. It does not claim mobile device validation, diagnostic performance, or removal of all vulnerabilities. It does not change Expo SDK, React Native, React, package manifests, or the lockfile.

## 8. Official references

- Expo SDK 58 reference and compatibility matrix: https://docs.expo.dev/versions/v58.0.0/
- Expo SDK 58 release notes: https://expo.dev/changelog/sdk-58
- Expo SDK 57 release notes and maintenance / regression notes: https://expo.dev/changelog/sdk-57
- Expo SDK 56 release notes: https://expo.dev/changelog/sdk-56
- Expo SDK 55 release notes: https://expo.dev/changelog/sdk-55
- Expo incremental upgrade guidance: https://docs.expo.dev/workflow/upgrading-expo-sdk-walkthrough/
- React Native 0.89 release notes (Expo SDK 59 integration path): https://reactnative.dev/blog/2026/12/09/react-native-0.89
- Expo SDK-specific bundled module maps: https://github.com/expo/expo/tree/sdk-58/packages/expo

---
**Decision:** SDK 58 is the target; execute 54 → 55 → 56 → 57 → 58 in isolated, tested steps. No dependency changes are authorized by this planning document.
