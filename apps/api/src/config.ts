import path from "node:path";

export type ApiConfig = {
  port: number;
  corsOrigins: string[];
  artifactsDir: string;
  qualityInputDir?: string;
  pythonExecutable?: string;
  pythonTimeoutMs?: number;
  supabaseUrl?: string;
  supabaseJwtSecret?: string;
  supabaseJwksUrl?: string;
};

export function loadConfig(env: NodeJS.ProcessEnv = process.env): ApiConfig {
  const port = Number(env.PORT || 4000);
  const corsOrigins = (env.CORS_ORIGIN || "http://localhost:8081,http://localhost:19006")
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean);

  const artifactsDir = path.resolve(
    env.SMARTBIO_ARTIFACTS_DIR || path.join(process.cwd(), "../../outputs/local"),
  );
  const qualityInputDir = env.SMARTBIO_QUALITY_INPUT_DIR?.trim()
    ? path.resolve(env.SMARTBIO_QUALITY_INPUT_DIR.trim())
    : undefined;
  const pythonExecutable =
    env.SMARTBIO_PYTHON_EXECUTABLE?.trim() ||
    (process.platform === "win32" ? "python" : "python3");
  const pythonTimeoutMs = Number(env.SMARTBIO_PYTHON_TIMEOUT_MS || 180_000);

  if (!Number.isInteger(pythonTimeoutMs) || pythonTimeoutMs < 1_000 || pythonTimeoutMs > 900_000) {
    throw new Error("SMARTBIO_PYTHON_TIMEOUT_MS must be an integer between 1000 and 900000.");
  }

  const supabaseUrl = env.SUPABASE_URL?.trim().replace(/\/$/, "") || undefined;
  const supabaseJwtSecret = env.SUPABASE_JWT_SECRET?.trim() || undefined;
  const supabaseJwksUrl =
    env.SUPABASE_JWKS_URL?.trim() ||
    (supabaseUrl ? `${supabaseUrl}/auth/v1/.well-known/jwks.json` : undefined);

  return {
    port,
    corsOrigins,
    artifactsDir,
    qualityInputDir,
    pythonExecutable,
    pythonTimeoutMs,
    supabaseUrl,
    supabaseJwtSecret,
    supabaseJwksUrl,
  };
}
