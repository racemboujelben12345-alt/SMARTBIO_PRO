import Constants from "expo-constants";

const configured = process.env.EXPO_PUBLIC_API_URL;
const extra = Constants.expoConfig?.extra as { apiUrl?: string } | undefined;
export const API_BASE_URL = (configured || extra?.apiUrl || "http://localhost:4000").replace(/\/$/, "");

export type ResearchOverview = {
  status: "available" | "not_configured";
  artifactCount: number;
  artifactTypes: string[];
  message: string;
};

export async function getResearchOverview(): Promise<ResearchOverview> {
  const response = await fetch(`${API_BASE_URL}/api/v1/research/overview`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) throw new Error(`Research API returned ${response.status}`);
  return response.json() as Promise<ResearchOverview>;
}
