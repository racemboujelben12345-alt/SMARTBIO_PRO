import { Router } from "express";
export const healthRouter = Router();
healthRouter.get("/", (_req, res) => res.json({ service: "smartbio-api", status: "ok", version: "1.0.0" }));
