import "dotenv/config";
import express from "express";
import cors from "cors";
import helmet from "helmet";
import { healthRouter } from "./routes/health.js";
import { researchRouter } from "./routes/research.js";

const app = express();
const port = Number(process.env.PORT || 4000);
const allowedOrigins = (process.env.CORS_ORIGIN || "http://localhost:8081,http://localhost:19006").split(",").map((value) => value.trim());

app.use(helmet());
app.use(cors({ origin: (origin, callback) => {
  if (!origin || allowedOrigins.includes("*") || allowedOrigins.includes(origin)) return callback(null, true);
  return callback(new Error("Origin is not allowed by CORS"));
} }));
app.use(express.json({ limit: "64kb" }));
app.use("/health", healthRouter);
app.use("/api/v1/research", researchRouter);
app.use((_req, res) => res.status(404).json({ error: "Not found" }));
app.listen(port, "0.0.0.0", () => {
  console.log(`SMARTBIO API listening on http://localhost:${port}`);
});
