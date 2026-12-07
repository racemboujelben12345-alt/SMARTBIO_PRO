import assert from "node:assert/strict";
import test from "node:test";
import { formatAuthError } from "../src/lib/authErrors.js";
import {
  formatAnatomicalSite,
  formatIllumination,
  isValidSiteForBranch,
  ROI_BY_BRANCH,
} from "../src/lib/types.js";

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
