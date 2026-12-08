export type BiomarkerBranch = "hemoglobin" | "bilirubin";

export type AnatomicalSite =
  | "conjunctiva"
  | "nailbed"
  | "forehead"
  | "sternum"
  | "abdomen";

export type IlluminationCondition =
  | "ambient_controlled"
  | "flash_off"
  | "flash_on"
  | "unknown";

export type UserProfile = {
  id: string;
  email: string;
  fullName: string;
  organization: string;
  role: string;
  createdAt?: string;
  updatedAt?: string;
};

export type ResearchSession = {
  id: string;
  ownerId: string;
  biomarkerBranch: BiomarkerBranch;
  anatomicalSite: AnatomicalSite;
  illuminationCondition: IlluminationCondition;
  devicePlatform: "android" | "ios" | "web" | "unknown";
  localImageCaptured: boolean;
  notes: string;
  qualityStatus: "not_assessed" | "pending_review";
  analysisStatus: "unavailable" | "pending_python_pipeline";
  createdAt: string;
};

export const BIOMARKER_OPTIONS: Array<{
  value: BiomarkerBranch;
  label: string;
  shortLabel: string;
  description: string;
}> = [
  {
    value: "hemoglobin",
    label: "Hemoglobin (Hb)",
    shortLabel: "Hemoglobin",
    description: "Separate research branch for conjunctiva or nailbed imaging.",
  },
  {
    value: "bilirubin",
    label: "Bilirubin",
    shortLabel: "Bilirubin",
    description: "Separate research branch for forehead, sternum, or abdomen imaging.",
  },
];

export const ROI_BY_BRANCH: Record<
  BiomarkerBranch,
  Array<{ value: AnatomicalSite; label: string }>
> = {
  hemoglobin: [
    { value: "conjunctiva", label: "Conjunctiva" },
    { value: "nailbed", label: "Nail bed" },
  ],
  bilirubin: [
    { value: "forehead", label: "Forehead" },
    { value: "sternum", label: "Sternum" },
    { value: "abdomen", label: "Abdomen" },
  ],
};

export const ILLUMINATION_OPTIONS: Array<{
  value: IlluminationCondition;
  label: string;
}> = [
  { value: "ambient_controlled", label: "Controlled ambient" },
  { value: "flash_off", label: "Flash off" },
  { value: "flash_on", label: "Flash on" },
  { value: "unknown", label: "Unknown / unverified" },
];

export function isValidSiteForBranch(
  branch: BiomarkerBranch,
  site: AnatomicalSite,
): boolean {
  return ROI_BY_BRANCH[branch].some((item) => item.value === site);
}

export function formatAnatomicalSite(site: AnatomicalSite): string {
  for (const branch of Object.values(ROI_BY_BRANCH)) {
    const match = branch.find((item) => item.value === site);
    if (match) return match.label;
  }
  return site;
}

export function formatIllumination(condition: IlluminationCondition): string {
  return (
    ILLUMINATION_OPTIONS.find((item) => item.value === condition)?.label ?? condition
  );
}
