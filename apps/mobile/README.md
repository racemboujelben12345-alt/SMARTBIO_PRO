# SMARTBIO mobile client

Cross-platform research application built with Expo, React Native, Expo Router, Supabase Auth, and TypeScript targeting Android, iOS, and Web.

## Run locally

From the repository root (`SMARTBIO_PRO-mobile`):

```bash
npm install --global pnpm@12.27.0
pnpm install --frozen-lockfile
# Configure apps/api/.env and apps/mobile/.env from .env.example
pnpm run dev:api
```

In a second terminal:

```bash
pnpm run dev:mobile
```

## Workflows

- **Authentication (`/auth`):** Email/password registration and sign-in, Google OAuth, persistent sessions (`expo-secure-store` on native, `localStorage` on web), and protected navigation.
- **Home:** Workspace overview, authenticated API connection status, saved session count, and quick workflow navigation.
- **Capture:** Biomarker branch (`Hemoglobin` / `Bilirubin`) + anatomical site (`TARGET_ROIS` contract) + lighting metadata, local device camera capture (images never leave the device), and non-identifying session logging.
- **Research:** Authenticated Node API artifact inventory, private researcher capture session history, scientific readiness checklist, and Python engine status.
- **Profile:** Minimal researcher profile (`name`, `email`, optional `organization` and `role`), password update, security summary, and sign-out.

## Deployment & configuration

See [../../docs/MOBILE_SUPABASE_AND_DEPLOYMENT.md](../../docs/MOBILE_SUPABASE_AND_DEPLOYMENT.md) for Supabase RLS setup, Google OAuth configuration, `expo export --platform web`, and `eas.json` build profiles.
