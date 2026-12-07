import { Router } from "express";
import { lstat, readdir, realpath, stat } from "node:fs/promises";
import path from "node:path";

const SUPPORTED_EXTENSIONS = new Set([".json", ".csv"]);
const MAX_DEPTH = 3;
const MAX_ARTIFACTS_LISTED = 50;
const MAX_FILE_BYTES = 25 * 1024 * 1024;

export type ArtifactInventoryItem = {
  name: string;
  extension: string;
  sizeBytes: number;
  updatedAt: string;
};

async function collectArtifacts(
  rootRealPath: string,
  directory: string,
  depth = 0,
): Promise<ArtifactInventoryItem[]> {
  if (depth > MAX_DEPTH) return [];

  let entries;
  try {
    entries = await readdir(directory, { withFileTypes: true });
  } catch {
    return [];
  }

  const found: ArtifactInventoryItem[] = [];

  for (const entry of entries) {
    if (entry.name.startsWith(".")) continue;
    const candidate = path.join(directory, entry.name);

    let linkInfo;
    try {
      linkInfo = await lstat(candidate);
    } catch {
      continue;
    }
    if (linkInfo.isSymbolicLink()) continue;

    let resolvedCandidate;
    try {
      resolvedCandidate = await realpath(candidate);
    } catch {
      continue;
    }
    if (
      resolvedCandidate !== rootRealPath &&
      !resolvedCandidate.startsWith(rootRealPath + path.sep)
    ) {
      continue;
    }

    if (entry.isDirectory()) {
      const nested = await collectArtifacts(rootRealPath, resolvedCandidate, depth + 1);
      found.push(...nested);
      continue;
    }

    const extension = path.extname(entry.name).toLowerCase();
    if (!entry.isFile() || !SUPPORTED_EXTENSIONS.has(extension)) continue;

    try {
      const info = await stat(resolvedCandidate);
      if (info.size > MAX_FILE_BYTES) continue;
      found.push({
        name: path.relative(rootRealPath, resolvedCandidate).replace(/\\/g, "/"),
        extension,
        sizeBytes: info.size,
        updatedAt: info.mtime.toISOString(),
      });
    } catch {
      continue;
    }
  }

  return found;
}

export function createResearchRouter(artifactRoot: string) {
  const router = Router();

  router.get("/overview", async (_req, res) => {
    let rootRealPath: string | null = null;
    try {
      rootRealPath = await realpath(artifactRoot);
    } catch {
      rootRealPath = null;
    }

    const items = rootRealPath ? await collectArtifacts(rootRealPath, rootRealPath) : [];
    items.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));

    const uniqueTypes = [...new Set(items.map((item) => item.extension))].sort();
    const configured = items.length > 0;

    res.json({
      status: configured ? "available" : "not_configured",
      artifactCount: items.length,
      artifactTypes: uniqueTypes,
      artifacts: items.slice(0, MAX_ARTIFACTS_LISTED),
      scientificStatus: "research_prototype",
      analysisAvailable: false,
      message: configured
        ? "Local report files detected; file contents and patient-level records are not exposed by this inventory endpoint."
        : "No local research artifacts detected. Configure SMARTBIO_ARTIFACTS_DIR to your local outputs/local directory.",
    });
  });

  router.get("/pipeline-status", (_req, res) => {
    res.json({
      scientificEngine: "smartbio (Python research package)",
      scientificStatus: "research_prototype",
      clinicalValidation: "not_validated",
      supportedBiomarkers: ["hemoglobin", "bilirubin"],
      roiContracts: {
        hemoglobin: ["conjunctiva", "nailbed"],
        bilirubin: ["forehead", "sternum", "abdomen"],
      },
      capabilities: [
        {
          id: "schema_canonicalization",
          label: "Schema discovery & canonicalization",
          status: "available_in_python",
          detail: "Run `python -m smartbio.cli discover` and `canonicalize` locally.",
        },
        {
          id: "integrity_leakage_audit",
          label: "Dataset integrity & patient-leakage audit",
          status: "available_in_python",
          detail: "Enforces patient-level separation and target provenance checks in Python.",
        },
        {
          id: "physics_audit",
          label: "Camera & optical physics audit",
          status: "available_in_python",
          detail: "Checks exposure, white balance, flash state, and geometry metadata.",
        },
        {
          id: "roi_annotation_review",
          label: "Anatomical ROI annotation review",
          status: "pending",
          detail: "Manual review pilot; automated anatomical localization is not yet validated.",
        },
        {
          id: "mobile_image_inference",
          label: "Automated mobile biomarker inference",
          status: "unavailable",
          detail: "Not implemented in the mobile/API layer. No clinical estimates are produced.",
        },
      ],
    });
  });

  return router;
}
