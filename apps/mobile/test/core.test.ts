import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";
import { formatAuthError } from "../src/lib/authErrors.js";
import { parseAuthCallbackParams } from "../src/lib/authCallback.js";
import {
  validateAuthForm,
  validateEmailInput,
} from "../src/lib/authValidation.js";
import {
  formatAnatomicalSite,
  formatIllumination,
  isValidSiteForBranch,
  ROI_BY_BRANCH,
} from "../src/lib/types.js";

const MOBILE_ROOT = path.resolve(import.meta.dirname, "..");

test("ROI_BY_BRANCH enforces Python package biomarker-to-ROI contracts", () => {
  assert.deepEqual(
    ROI_BY_BRANCH.hemoglobin.map((item) => item.value),
    ["conjunctiva", "nailbed"],
  );
  assert.deepEqual(
    ROI_BY_BRANCH.bilirubin.map((item) => item.value),
    ["forehead", "sternum", "abdomen"],
  );

  assert.equal(isValidSiteForBranch("hemoglobin", "conjunctiva"), true);
  assert.equal(isValidSiteForBranch("hemoglobin", "forehead"), false);
  assert.equal(isValidSiteForBranch("bilirubin", "sternum"), true);
  assert.equal(isValidSiteForBranch("bilirubin", "nailbed"), false);
});

test("format helpers produce clear human-readable labels", () => {
  assert.equal(formatAnatomicalSite("nailbed"), "Nail bed");
  assert.equal(formatAnatomicalSite("conjunctiva"), "Conjunctiva");
  assert.equal(formatIllumination("ambient_controlled"), "Controlled ambient");
});

test("formatAuthError translates technical Supabase errors into understandable messages", () => {
  assert.match(
    formatAuthError(new Error("Invalid login credentials")),
    /incorrect/i,
  );
  assert.match(
    formatAuthError(new Error("Email not confirmed")),
    /confirm your email/i,
  );
  assert.match(
    formatAuthError(new Error("User already registered")),
    /already exists/i,
  );
  assert.match(
    formatAuthError(new Error("Failed to fetch")),
    /internet connection/i,
  );
});

test("auth form validation catches invalid emails, short passwords, and missing signup names", () => {
  assert.match(validateEmailInput("") ?? "", /enter your email/i);
  assert.match(validateEmailInput("not-an-email") ?? "", /valid email/i);
  assert.equal(validateEmailInput("researcher@smartbio.org"), null);

  assert.match(
    validateAuthForm({
      mode: "signin",
      email: "researcher@smartbio.org",
      password: "short",
      fullName: "",
    }) ?? "",
    /at least 8 characters/i,
  );

  assert.match(
    validateAuthForm({
      mode: "signup",
      email: "researcher@smartbio.org",
      password: "valid-password-123",
      fullName: "A",
    }) ?? "",
    /full name/i,
  );

  assert.equal(
    validateAuthForm({
      mode: "signup",
      email: "researcher@smartbio.org",
      password: "valid-password-123",
      fullName: "Dr. Amina Benali",
    }),
    null,
  );
});

test("PWA manifest, service worker, and icon assets are present and consistent", () => {
  const manifestPath = path.join(MOBILE_ROOT, "public", "manifest.json");
  assert.equal(existsSync(manifestPath), true);

  const manifest = JSON.parse(readFileSync(manifestPath, "utf8")) as {
    name: string;
    short_name: string;
    display: string;
    theme_color: string;
    background_color: string;
    icons: Array<{ src: string; sizes: string; type: string }>;
  };

  assert.equal(manifest.name, "SMARTBIO PRO");
  assert.equal(manifest.short_name, "SMARTBIO");
  assert.equal(manifest.display, "standalone");
  assert.equal(manifest.theme_color, "#0F4C4C");
  assert.equal(manifest.background_color, "#F7F4EE");
  assert.ok(manifest.icons.length >= 3);

  for (const icon of manifest.icons) {
    const iconFile = path.join(
      MOBILE_ROOT,
      "public",
      icon.src.replace(/^\//, ""),
    );
    assert.equal(existsSync(iconFile), true, `Missing PWA icon: ${icon.src}`);
  }

  for (const asset of [
    "assets/icon.png",
    "assets/adaptive-icon.png",
    "assets/splash-icon.png",
    "public/favicon.png",
    "public/icons/apple-touch-icon.png",
  ]) {
    assert.equal(
      existsSync(path.join(MOBILE_ROOT, asset)),
      true,
      `Missing asset: ${asset}`,
    );
  }

  const swSource = readFileSync(
    path.join(MOBILE_ROOT, "public", "sw.js"),
    "utf8",
  );
  assert.match(swSource, /\/api\//);
  assert.match(swSource, /url\.origin !== self\.location\.origin/);
});


test("auth callback parser reads TokenHash confirmation links without consuming them", () => {
  const parsed = parseAuthCallbackParams(
    "http://localhost:8081/auth/callback?token_hash=sample-hash&type=email",
  );

  assert.equal(parsed.tokenHash, "sample-hash");
  assert.equal(parsed.type, "email");
  assert.equal(parsed.code, undefined);
});

test("auth callback parser decodes error descriptions exactly once", () => {
  const parsed = parseAuthCallbackParams(
    "http://localhost:8081/auth/callback?error_description=Email%20link%20is%20invalid",
  );

  assert.equal(parsed.errorDescription, "Email link is invalid");
});

test("mobile research screen displays results returned by the local Python quality runner", () => {
  const apiSource = readFileSync(
    path.join(MOBILE_ROOT, "src", "lib", "api.ts"),
    "utf8",
  );
  const screenSource = readFileSync(
    path.join(MOBILE_ROOT, "app", "(tabs)", "research.tsx"),
    "utf8",
  );

  assert.match(apiSource, /runLocalQualityAudit/);
  assert.match(apiSource, /\/api\/v1\/research\/quality\/run/);
  assert.match(apiSource, /"POST"/);
  assert.match(screenSource, /runLocalQualityAudit\(accessToken\)/);
  assert.match(screenSource, /quality_status_counts\.PASS/);
  assert.match(screenSource, /quality_status_counts\.REVIEW/);
  assert.match(screenSource, /quality_status_counts\.FAIL/);
  assert.match(screenSource, /engineering audit only/i);
  assert.match(screenSource, /photos captured on Android are not transferred/i);
});
