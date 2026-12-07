import { Router } from "express";

export function createMeRouter() {
  const router = Router();

  router.get("/", (req, res) => {
    if (!req.user) {
      res.status(401).json({ error: "Authentication required", code: "AUTH_REQUIRED" });
      return;
    }

    res.json({
      sessionVerified: true,
      user: req.user,
    });
  });

  return router;
}
