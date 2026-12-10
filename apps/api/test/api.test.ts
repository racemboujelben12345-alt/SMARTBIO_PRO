import assert from "node:assert/strict";
import { mkdtemp, mkdir, rm, writeFile } from "node:fs/promises";
import type { AddressInfo } from "node:net";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { SignJWT } from "jose";
import { createApp } from "../src/app.js";
import type { ApiConfig } from "../src/config.js";

const TEST_JWT_SECRET = "smartbio-test-jwt-secret-minimum-32-chars!!";
const TEST_SUPABASE_URL = "https://example.supabase.co";

async function withTestServer(
  overrides: Partial<ApiConfig>,
  run: (baseUrl: string) => Promise<void>,
) {
  const tempDir = await mkdtemp(path.join(os.tmpdir(), "smartbio-api-test-"));
  const config: ApiConfig = {
    port: 0,
    corsOrigins: ["http://localhost:8081"],
    artifactsDir: tempDir,
    supabaseUrl: TEST_SUPABASE_URL,
    supabaseJwtSecret: TEST_JWT_SECRET,
    ...overrides,
  };

  const app = createApp(config);
  const server = await new Promise<ReturnType<typeof app.listen>>((resolve) => {
    const instance = app.listen(0, "127.0.0.1", () => resolve(instance));
  });

  const address = server.address() as AddressInfo;
  const baseUrl = `http://127.0.0.1:${address.port}`;

  try {
    await run(baseUrl);
  } finally {
    await new Promise<void>((resolve, reject) => {
      server.close((err) => (err ? reject(err) : resolve()));
    });
    await rm(tempDir, { recursive: true, force: true });
  }
}

async function signTestJwt(
  claims: Record<string, unknown> = {},
  expiresIn = "10m",
  audience = "authenticated",
  issuer: string | null = `${TEST_SUPABASE_URL}/auth/v1`,
) {
  const key = new TextEncoder().encode(TEST_JWT_SECRET);
  const jwt = new SignJWT({
    email: "researcher@smartbio.org",
    role: "authenticated",
    app_metadata: { provider: "email" },
    ...claims,
  })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject("user-123");
  if (issuer) jwt.setIssuer(issuer);
  return jwt
    .setAudience(audience)
    .setIssuedAt()
    .setExpirationTime(expiresIn)
    .sign(key);
}

test("GET /health is public and reports auth configuration status", async () => {
  await withTestServer({}, async (baseUrl) => {
    const res = await fetch(`${baseUrl}/health`);
    assert.equal(res.status, 200);
    const body = (await res.json()) as Record<string, unknown>;
    assert.equal(body.service, "smartbio-api");
    assert.equal(body.status, "ok");
    assert.equal(body.authConfigured, true);
  });
});

test("protected routes fail closed with 503 when auth is not configured", async () => {
  await withTestServer(
    { supabaseUrl: undefined, supabaseJwksUrl: undefined, supabaseJwtSecret: undefined },
    async (baseUrl) => {
      const res = await fetch(`${baseUrl}/api/v1/research/overview`);
      assert.equal(res.status, 503);
      const body = (await res.json()) as Record<string, unknown>;
      assert.equal(body.code, "AUTH_NOT_CONFIGURED");
    },
  );
});

test("protected routes reject missing or invalid Bearer tokens", async () => {
  await withTestServer({}, async (baseUrl) => {
    const missing = await fetch(`${baseUrl}/api/v1/research/overview`);
    assert.equal(missing.status, 401);

    const badToken = await fetch(`${baseUrl}/api/v1/me`, {
      headers: { Authorization: "Bearer not-a-jwt" },
    });
    assert.equal(badToken.status, 401);

    const wrongAudToken = await signTestJwt({}, "10m", "anon");
    const wrongAudRes = await fetch(`${baseUrl}/api/v1/me`, {
      headers: { Authorization: `Bearer ${wrongAudToken}` },
    });
    assert.equal(wrongAudRes.status, 401);
  });
});



test("protected routes reject JWTs with a wrong or missing issuer", async () => {
  await withTestServer({}, async (baseUrl) => {
    const wrongIssuer = await signTestJwt({}, "10m", "authenticated", "https://attacker.example/auth/v1");
    const wrongIssuerRes = await fetch(`${baseUrl}/api/v1/me`, {
      headers: { Authorization: `Bearer ${wrongIssuer}` },
    });
    assert.equal(wrongIssuerRes.status, 401);

    const missingIssuer = await signTestJwt({}, "10m", "authenticated", null);
    const missingIssuerRes = await fetch(`${baseUrl}/api/v1/me`, {
      headers: { Authorization: `Bearer ${missingIssuer}` },
    });
    assert.equal(missingIssuerRes.status, 401);
  });
});

test("protected routes fail closed when SUPABASE_URL is missing", async () => {
  await withTestServer({ supabaseUrl: undefined }, async (baseUrl) => {
    const healthRes = await fetch(`${baseUrl}/health`);
    assert.equal(healthRes.status, 200);
    const health = (await healthRes.json()) as Record<string, unknown>;
    assert.equal(health.authConfigured, false);

    const token = await signTestJwt({}, "10m", "authenticated", "https://attacker.example/auth/v1");
    const res = await fetch(`${baseUrl}/api/v1/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    assert.equal(res.status, 503);
    const body = (await res.json()) as Record<string, unknown>;
    assert.equal(body.code, "AUTH_NOT_CONFIGURED");
  });
});

test("protected routes reject expired JWTs", async () => {
  await withTestServer({}, async (baseUrl) => {
    const expiredToken = await signTestJwt({}, "-1s");
    const res = await fetch(`${baseUrl}/api/v1/me`, {
      headers: { Authorization: `Bearer ${expiredToken}` },
    });
    assert.equal(res.status, 401);
  });
});

test("authenticated requests return verified user info, safe artifact metadata, and honest pipeline status", async () => {
  const artifactDir = await mkdtemp(path.join(os.tmpdir(), "smartbio-artifacts-"));
  try {
    await writeFile(path.join(artifactDir, "audit_summary.json"), '{"secret_patient":"do_not_expose"}');
    await mkdir(path.join(artifactDir, "nested"));
    await writeFile(path.join(artifactDir, "nested", "metrics.csv"), "a,b\n1,2\n");
    await writeFile(path.join(artifactDir, "raw_sample.jpg"), "binary");
    await writeFile(path.join(artifactDir, ".hidden.json"), "{}");

    await withTestServer({ artifactsDir: artifactDir }, async (baseUrl) => {
      const token = await signTestJwt();
      const headers = { Authorization: `Bearer ${token}` };

      const meRes = await fetch(`${baseUrl}/api/v1/me`, { headers });
      assert.equal(meRes.status, 200);
      const meBody = (await meRes.json()) as { sessionVerified: boolean; user: { id: string; email: string } };
      assert.equal(meBody.sessionVerified, true);
      assert.equal(meBody.user.id, "user-123");
      assert.equal(meBody.user.email, "researcher@smartbio.org");

      const overviewRes = await fetch(`${baseUrl}/api/v1/research/overview`, { headers });
      assert.equal(overviewRes.status, 200);
      const overview = (await overviewRes.json()) as {
        status: string;
        artifactCount: number;
        artifactTypes: string[];
        artifacts: Array<{ name: string; extension: string }>;
        analysisAvailable: boolean;
      };
      assert.equal(overview.status, "available");
      assert.equal(overview.artifactCount, 2);
      assert.deepEqual(overview.artifactTypes, [".csv", ".json"]);
      assert.equal(overview.analysisAvailable, false);
      assert.equal(
        JSON.stringify(overview).includes("do_not_expose"),
        false,
        "Report file contents must never be exposed",
      );

      const pipelineRes = await fetch(`${baseUrl}/api/v1/research/pipeline-status`, { headers });
      assert.equal(pipelineRes.status, 200);
      const pipeline = (await pipelineRes.json()) as {
        clinicalValidation: string;
        capabilities: Array<{ id: string; status: string }>;
      };
      assert.equal(pipeline.clinicalValidation, "not_validated");
      const imageQuality = pipeline.capabilities.find((c) => c.id === "image_quality_audit");
      assert.equal(imageQuality?.status, "pending");
      const inference = pipeline.capabilities.find((c) => c.id === "mobile_image_inference");
      assert.equal(inference?.status, "unavailable");

      const uploadRes = await fetch(`${baseUrl}/api/v1/uploads`, {
        method: "POST",
        headers,
      });
      assert.equal(uploadRes.status, 501);
    });
  } finally {
    await rm(artifactDir, { recursive: true, force: true });
  }
});

test("authenticated quality-run endpoint stays disabled unless a local input folder is configured", async () => {
  await withTestServer({}, async (baseUrl) => {
    const token = await signTestJwt();
    const response = await fetch(`${baseUrl}/api/v1/research/quality/run`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ imagesDir: "../../data/raw", outputDir: "/tmp/client-output" }),
    });
    assert.equal(response.status, 503);
    const body = (await response.json()) as { code: string };
    assert.equal(body.code, "QUALITY_RUNNER_NOT_CONFIGURED");
  });
});
