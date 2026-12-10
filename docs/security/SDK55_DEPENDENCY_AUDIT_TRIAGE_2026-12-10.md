# SDK 55 dependency audit triage — 2026-12-10

This note records the dependency-level review for the Expo SDK 55 migration branch. It does not claim that the application has undergone a security penetration test.

## Remediated: `decode-uri-component`

Resolved dependency path:

`expo-router@55.0.18 → query-string@7.1.3 → decode-uri-component@0.2.2`

The lockfile audit reports both the older advisory and the high-severity quadratic-time denial-of-service advisory for this package. The GitHub-reviewed advisory marks versions through 0.5.0 as affected and 0.5.1 as patched.

A narrowly scoped pnpm override is declared in `pnpm-workspace.yaml` only for the `query-string@7.1.3` consumer:

`query-string@7.1.3>decode-uri-component = 0.5.1`

This avoids changing unrelated consumers of the package. Compatibility must be confirmed by the normal workspace tests, TypeScript checks, and Expo web export on this branch.

## Triaged, not force-upgraded: `zod`

Resolved dependency path:

`expo@55.0.32 → @expo/cli@55.0.37 → zod@3.25.76`

The audit finding is in Expo's local development CLI dependency tree, not in the SMARTBIO_PRO API's declared runtime dependencies. The published advisory names 4.6.6 as the patched version. Forcing Zod 4 into this SDK 55 CLI dependency would cross the CLI's declared Zod 3 major-version contract and is not a safe downstream patch.

Expo maintainers discussed the finding in expo/expo issue #52470 and stated that the reported resource-exhaustion path is not a production-deployed server path; it is tied to local CLI/dev-server behavior and an experimental MCP dev-plugin path that is not enabled by default. The upstream issue was labelled for SDK 58, and the linked CLI change removes Zod from the newer CLI line. No SDK 55-compatible published CLI patch was confirmed during this review.

Accordingly:
- Do not force an incompatible Zod 4 override into SDK 55.
- Do not hide or suppress the Zod advisory in the audit report.
- Keep the remaining Zod finding visible and re-evaluate when Expo publishes an SDK 55-compatible CLI release or backport.

## Validation status

The branch must pass the repository's normal CI and dependency-audit workflow after lockfile regeneration. A successful software CI run is not a substitute for reviewing the retained Zod advisory, nor for physical Android/iOS device testing.
