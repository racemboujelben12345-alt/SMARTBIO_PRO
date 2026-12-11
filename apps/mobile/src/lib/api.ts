import Constants from "expo-constants";
import { Platform } from "react-native";
import type { BiomarkerBranch } from "./types";

const configured = process.env.EXPO_PUBLIC_API_URL;
const extra = Constants.expoConfig?.extra as { apiUrl?: string } | undefined;
const localHost =
  Platform.OS === "android" ? "http://10.0.2.2:4000" : "http://localhost:4000";

export const API_BASE_URL = (configured || extra?.apiUrl || localHost).replace(
  /\/$/,
  "",
);

export type ArtifactInventoryItem = {
  name: string;
  extension: string;
  sizeBytes: number;
  updatedAt: string;
};

export type ResearchOverview = {
  status: "available" | "not_configured";
  artifactCount: number;
  artifactTypes: string[];
  artifacts: ArtifactInventoryItem[];
  scientificStatus: "research_prototype";
  analysisAvailable: boolean;
  message: string;
};

export type PipelineCapability = {
  id: string;
  label: string;
  status: "available_in_python" | "pending" | "unavailable";
  detail: string;
};

export type PipelineStatus = {
  scientificEngine: string;
  scientificStatus: "research_prototype";
  clinicalValidation: "not_validated";
  supportedBiomarkers: BiomarkerBranch[];
  roiContracts: Record<BiomarkerBranch, string[]>;
  capabilities: PipelineCapability[];
};

export type QualityRunResult = {
  runId: string;
  status: "completed";
  summary: {
    records: number;
    quality_status_counts: {
      PASS: number;
      REVIEW: number;
      FAIL: number;
    };
    pass_rate: number;
    review_rate: number;
    fail_rate: number;
    raw_images_modified: false;
    scientific_status: "engineering_audit_only";
    note: string;
  };
  artifacts: {
    qualityCsv: "quality.csv";
    summaryJson: "summary.json";
  };
};

async function fetchAuthenticatedJson<T>(
  path: string,
  accessToken: string,
  method: "GET" | "POST" = "GET",
): Promise<T> {
  if (!accessToken) {
    throw new Error("Sign in is required before querying the research API.");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
  });

  if (!response.ok) {
    let serverMessage = `Research API returned ${response.status}`;
    try {
      const body = (await response.json()) as { error?: string };
      if (body.error) serverMessage = body.error;
    } catch {
      // Ignore JSON parsing errors for non-JSON responses
    }
    throw new Error(serverMessage);
  }

  return response.json() as Promise<T>;
}

export function getResearchOverview(accessToken: string): Promise<ResearchOverview> {
  return fetchAuthenticatedJson<ResearchOverview>(
    "/api/v1/research/overview",
    accessToken,
  );
}

export function getPipelineStatus(accessToken: string): Promise<PipelineStatus> {
  return fetchAuthenticatedJson<PipelineStatus>(
    "/api/v1/research/pipeline-status",
    accessToken,
  );
}

export function runLocalQualityAudit(accessToken: string): Promise<QualityRunResult> {
  return fetchAuthenticatedJson<QualityRunResult>(
    "/api/v1/research/quality/run",
    accessToken,
    "POST",
  );
}
