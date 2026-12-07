import { supabase } from "./supabase";
import type {
  AnatomicalSite,
  BiomarkerBranch,
  IlluminationCondition,
  ResearchSession,
  UserProfile,
} from "./types";

type ProfileRow = {
  id: string;
  email: string;
  full_name: string | null;
  organization: string | null;
  role: string | null;
  created_at?: string;
  updated_at?: string;
};

type SessionRow = {
  id: string;
  owner_id: string;
  biomarker_branch: BiomarkerBranch;
  anatomical_site: AnatomicalSite;
  illumination_condition: IlluminationCondition;
  device_platform: "android" | "ios" | "web" | "unknown";
  local_image_captured: boolean;
  notes: string | null;
  quality_status: "not_assessed" | "pending_review";
  analysis_status: "unavailable" | "pending_python_pipeline";
  created_at: string;
};

function mapProfile(row: ProfileRow): UserProfile {
  return {
    id: row.id,
    email: row.email,
    fullName: row.full_name ?? "",
    organization: row.organization ?? "",
    role: row.role ?? "",
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

function mapSession(row: SessionRow): ResearchSession {
  return {
    id: row.id,
    ownerId: row.owner_id,
    biomarkerBranch: row.biomarker_branch,
    anatomicalSite: row.anatomical_site,
    illuminationCondition: row.illumination_condition,
    devicePlatform: row.device_platform,
    localImageCaptured: Boolean(row.local_image_captured),
    notes: row.notes ?? "",
    qualityStatus: row.quality_status,
    analysisStatus: row.analysis_status,
    createdAt: row.created_at,
  };
}

export async function fetchUserProfile(userId: string): Promise<UserProfile | null> {
  if (!supabase) return null;
  const { data, error } = await supabase
    .from("user_profiles")
    .select("id, email, full_name, organization, role, created_at, updated_at")
    .eq("id", userId)
    .maybeSingle();

  if (error) throw error;
  return data ? mapProfile(data as ProfileRow) : null;
}

export async function upsertUserProfile(profile: {
  id: string;
  email: string;
  fullName: string;
  organization: string;
  role: string;
}): Promise<UserProfile> {
  if (!supabase) {
    throw new Error("Supabase is not configured.");
  }

  const { data, error } = await supabase
    .from("user_profiles")
    .upsert(
      {
        id: profile.id,
        email: profile.email,
        full_name: profile.fullName.trim(),
        organization: profile.organization.trim(),
        role: profile.role.trim(),
      },
      { onConflict: "id" },
    )
    .select("id, email, full_name, organization, role, created_at, updated_at")
    .single();

  if (error) throw error;
  return mapProfile(data as ProfileRow);
}

export async function listResearchSessions(
  ownerId: string,
  limit = 20,
): Promise<ResearchSession[]> {
  if (!supabase) return [];

  const { data, error } = await supabase
    .from("research_sessions")
    .select(
      "id, owner_id, biomarker_branch, anatomical_site, illumination_condition, device_platform, local_image_captured, notes, quality_status, analysis_status, created_at",
    )
    .eq("owner_id", ownerId)
    .order("created_at", { ascending: false })
    .limit(limit);

  if (error) throw error;
  return ((data ?? []) as SessionRow[]).map(mapSession);
}

export async function createResearchSession(input: {
  ownerId: string;
  biomarkerBranch: BiomarkerBranch;
  anatomicalSite: AnatomicalSite;
  illuminationCondition: IlluminationCondition;
  devicePlatform: "android" | "ios" | "web" | "unknown";
  localImageCaptured: boolean;
  notes: string;
}): Promise<ResearchSession> {
  if (!supabase) {
    throw new Error("Supabase is not configured.");
  }

  // Strictly metadata only — raw image URIs and patient PII are never transmitted.
  const { data, error } = await supabase
    .from("research_sessions")
    .insert({
      owner_id: input.ownerId,
      biomarker_branch: input.biomarkerBranch,
      anatomical_site: input.anatomicalSite,
      illumination_condition: input.illuminationCondition,
      device_platform: input.devicePlatform,
      local_image_captured: input.localImageCaptured,
      notes: input.notes.trim().slice(0, 500),
      quality_status: "not_assessed",
      analysis_status: "unavailable",
    })
    .select(
      "id, owner_id, biomarker_branch, anatomical_site, illumination_condition, device_platform, local_image_captured, notes, quality_status, analysis_status, created_at",
    )
    .single();

  if (error) throw error;
  return mapSession(data as SessionRow);
}

export async function deleteResearchSession(sessionId: string): Promise<void> {
  if (!supabase) {
    throw new Error("Supabase is not configured.");
  }
  const { error } = await supabase
    .from("research_sessions")
    .delete()
    .eq("id", sessionId);
  if (error) throw error;
}
