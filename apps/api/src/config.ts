import path from "node:path";

export type ApiConfig = {
  port: number;
  corsOrigins: string[];
  artifactsDir: string;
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

  const supabaseUrl = env.SUPABASE_URL?.trim().replace(/\/$/, "") || undefined;
  const supabaseJwtSecret = env.SUPABASE_JWT_SECRET?.trim() || undefined;
  const supabaseJwksUrl =
    env.SUPABASE_JWKS_URL?.trim() ||
    (supabaseUrl ? `${supabaseUrl}/auth/v1/.well-known/jwks.json` : undefined);

  return {
    port,
    corsOrigins,
    artifactsDir,
    supabaseUrl,
    supabaseJwtSecret,
    supabaseJwksUrl,
  };
}
