import { Router } from "express";

export function createHealthRouter(authConfigured: boolean) {
  const router = Router();
  router.get("/", (_req, res) => {
    res.json({
      service: "smartbio-api",
      status: "ok",
      version: "1.0.0",
      authConfigured,
    });
  });
  return router;
}
