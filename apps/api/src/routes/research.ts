import { Router } from "express";
import { readdir, stat } from "node:fs/promises";
import path from "node:path";

export const researchRouter = Router();
const artifactRoot = path.resolve(process.env.SMARTBIO_ARTIFACTS_DIR || path.join(process.cwd(), "../../outputs/local"));
const supported = new Set([".json", ".csv"]);

async function listArtifacts(directory: string, depth = 0): Promise<string[]> {
  if (depth > 3) return [];
  let entries;
  try { entries = await readdir(directory, { withFileTypes: true }); }
  catch { return []; }
  const found: string[] = [];
  for (const entry of entries) {
    if (entry.name.startsWith(".")) continue;
    const full = path.join(directory, entry.name);
    if (entry.isDirectory()) found.push(...await listArtifacts(full, depth + 1));
    else if (entry.isFile() && supported.has(path.extname(entry.name).toLowerCase())) {
      const info = await stat(full);
      if (info.size <= 25 * 1024 * 1024) found.push(path.extname(entry.name).toLowerCase());
    }
  }
  return found;
}

researchRouter.get("/overview", async (_req, res) => {
  const types = await listArtifacts(artifactRoot);
  const uniqueTypes = [...new Set(types)].sort();
  const configured = types.length > 0;
  res.json({
    status: configured ? "available" : "not_configured",
    artifactCount: types.length,
    artifactTypes: uniqueTypes,
    message: configured ? "Local report files detected; contents are not exposed by this summary endpoint." : "No local research artifacts detected. Configure SMARTBIO_ARTIFACTS_DIR to your local outputs/local folder."
  });
});
