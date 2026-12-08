import express from "express";
import cors from "cors";
import helmet from "helmet";
import type { ApiConfig } from "./config.js";
import { createAuthMiddleware, isAuthConfigured } from "./middleware/auth.js";
import { createHealthRouter } from "./routes/health.js";
import { createMeRouter } from "./routes/me.js";
import { createResearchRouter } from "./routes/research.js";

export function createApp(config: ApiConfig) {
  const app = express();
  const authConfigured = isAuthConfigured({
    supabaseUrl: config.supabaseUrl,
    supabaseJwksUrl: config.supabaseJwksUrl,
    supabaseJwtSecret: config.supabaseJwtSecret,
  });

  const requireAuth = createAuthMiddleware({
    supabaseUrl: config.supabaseUrl,
    supabaseJwksUrl: config.supabaseJwksUrl,
    supabaseJwtSecret: config.supabaseJwtSecret,
  });

  app.disable("x-powered-by");
  app.use(helmet());
  app.use(
    cors({
      origin: (origin, callback) => {
        if (
          !origin ||
          config.corsOrigins.includes("*") ||
          config.corsOrigins.includes(origin)
        ) {
          return callback(null, true);
        }
        return callback(new Error("Origin is not allowed by CORS"));
      },
    }),
  );
  app.use(express.json({ limit: "32kb" }));

  // Public health endpoint (non-sensitive operational check only)
  app.use("/health", createHealthRouter(authConfigured));

  // Protected API routes (Supabase JWT required)
  app.use("/api/v1/me", requireAuth, createMeRouter());
  app.use("/api/v1/research", requireAuth, createResearchRouter(config.artifactsDir));

  // Explicit boundary: raw image uploads are not accepted by this API
  app.post("/api/v1/uploads", requireAuth, (_req, res) => {
    res.status(501).json({
      error: "Raw research image uploads are disabled by design. Images remain on the capture device.",
      code: "UPLOADS_DISABLED",
    });
  });

  app.use((err: Error, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
    if (err.message === "Origin is not allowed by CORS") {
      res.status(403).json({ error: "Origin is not allowed by CORS", code: "CORS_FORBIDDEN" });
      return;
    }
    res.status(500).json({ error: "Internal server error", code: "INTERNAL_ERROR" });
  });

  app.use((_req, res) => {
    res.status(404).json({ error: "Not found", code: "NOT_FOUND" });
  });

  return app;
}
