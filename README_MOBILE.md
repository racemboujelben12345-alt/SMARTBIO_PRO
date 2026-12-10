# SMARTBIO application architecture

SMARTBIO's product interface is a cross-platform application for Android, iOS and Web.

- **Mobile + responsive web:** Expo / React Native / TypeScript in `apps/mobile`
- **Backend API:** Node.js / Express / TypeScript in `apps/api` (JWT-verified protected endpoints)
- **Authentication & RLS database:** Supabase Auth (Email/Password + Google OAuth) + Postgres schema in `supabase/migrations/001_initial_schema.sql`
- **Design system:** warm ivory, deep teal, muted sage and terracotta design tokens, custom biomedical care motif, responsive layouts, accessible controls, Lucide icons
- **Research engine:** existing Python package under `src/smartbio`; remains the source of scientific processing and validation logic

## Local development & quick launch

Requires Node.js 20.19+ and pnpm 12.27.0 (pinned in the root package manifest).

**Without typing terminal commands on Windows:** double-click `Launch-SMARTBIO-PRO.bat` to start the production web bundle and open `http://localhost:8081`, then click **Install SMARTBIO PRO** in Edge or Chrome to add a standalone Windows Desktop icon.

**From a terminal:**
```bash
npm install --global pnpm@12.27.0
pnpm install --frozen-lockfile
# Configure apps/api/.env and apps/mobile/.env from their .env.example files
pnpm run dev:api
# second terminal
pnpm run dev:mobile
```

**Production web build & local server:**
```bash
pnpm run build:api
pnpm run build:web
pnpm run serve:web
```

See [docs/MOBILE_SUPABASE_AND_DEPLOYMENT.md](docs/MOBILE_SUPABASE_AND_DEPLOYMENT.md) for Supabase SQL migration, Google OAuth, Windows PWA desktop installation, Expo Web export, and Android/iOS EAS Build instructions.

## Data and scientific boundaries

- Raw datasets and patient images remain local; never commit them or upload them to public services.
- User profile data (`user_profiles`) is stored separately from acquisition metadata (`research_sessions`), both enforced with Row Level Security.
- The Node.js API verifies Supabase JWTs on `/api/v1/*` and exposes only local artifact inventory metadata and honest pipeline status—never raw image uploads or report contents.
- The interface displays missing or unimplemented evidence (e.g., quality assessment and biomarker analysis) as pending or unavailable.
- SMARTBIO remains a non-diagnostic research prototype. No clinical validation or model performance is claimed.
