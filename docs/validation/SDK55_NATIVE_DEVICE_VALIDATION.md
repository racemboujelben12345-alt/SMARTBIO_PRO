# Expo SDK 55 — Native Build and Device Validation

**Status:** planned; no native Android/iOS build or physical-device test is claimed by this document.

## Scope

Validate the native application after the Expo SDK 55 migration. Existing CI and Expo Web Export do not substitute for EAS native builds or physical-device smoke tests.

## Preconditions

- Use the repository's committed `pnpm-lock.yaml` and install with `pnpm install --frozen-lockfile`.
- Confirm the EAS project is linked to the intended Expo account and project.
- Configure an `EXPO_TOKEN` in the operator's local environment or an approved CI secret store. Never commit the token or print it in logs.
- Confirm Android signing credentials and, for a physical iOS build, Apple Developer account/team and signing credentials are available through EAS.
- Use synthetic/demo data only. Do not upload patient images, identifiable data, or private research datasets to build services.

## Build commands

Run from the repository root:

```bash
pnpm --filter @smartbio/mobile exec eas whoami
pnpm --filter @smartbio/mobile exec eas project:info
pnpm --filter @smartbio/mobile exec eas build --platform android --profile preview --non-interactive
pnpm --filter @smartbio/mobile exec eas build --platform ios --profile preview --non-interactive
```

The Android preview profile is configured to produce an APK. The iOS preview profile sets `simulator: false`, so the intended artifact is for a physical device. EAS may request account or signing setup before either build can start.

Do not run production builds or submit binaries as part of this validation gate.

## Physical-device smoke tests

Record device model, OS version, app version, build ID, date, tester, and outcome for each test.

- [ ] Install the Android APK on a supported physical Android device.
- [ ] Install the iOS build on a supported physical iPhone using the approved distribution method.
- [ ] App launches and remains stable after a cold start.
- [ ] Camera permission prompt is shown with the expected project wording.
- [ ] Denying camera permission produces a safe, understandable state.
- [ ] Granting camera permission allows capture; no microphone permission is requested for the configured camera plugin.
- [ ] Captured test image is previewed correctly and the retake/cancel path works.
- [ ] Secure Store-backed session behavior works without exposing tokens in logs.
- [ ] API connectivity and authentication behavior are checked against a non-production test environment.
- [ ] Offline, timeout, and expired-session states fail safely.
- [ ] No patient or identifiable data is used in this smoke test.

## Evidence and exit criteria

Attach EAS build URLs and sanitized logs, plus a completed device test record. Mark Android and iOS separately as **PASS**, **FAIL**, or **BLOCKED**. A successful cloud build alone is not a physical-device pass.

This gate validates packaging and basic application behavior only. It does not validate optical biomarker estimates, analytical performance, clinical accuracy, or clinical safety.
