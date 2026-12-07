# SMARTBIO PRO Mobile — Supabase, Google OAuth & Deployment Guide

This document explains how to configure **Supabase Authentication**, **Row Level Security (RLS)**, **Google OAuth**, the **Node.js Research API**, **Expo Web**, and **EAS Build**.

---

## 1. Security & Scientific Boundaries

- **Client keys only in `apps/mobile`:** Only `EXPO_PUBLIC_SUPABASE_URL` and `EXPO_PUBLIC_SUPABASE_ANON_KEY` belong in `apps/mobile/.env`. Never place `SUPABASE_SERVICE_ROLE_KEY`, database passwords, or `SUPABASE_JWT_SECRET` in `apps/mobile`.
- **Data separation:** `public.user_profiles` stores researcher identity (`full_name`, `email`, `organization`, `role`). `public.research_sessions` stores non-identifying acquisition metadata only.
- **No raw image uploads:** Captured photos stay strictly on the capture device. Neither Supabase Storage nor the Node.js API accepts raw patient/research images.
- **Python scientific source of truth:** All biophysical checks, dataset audits, patient-safe splits, and modeling live in `src/smartbio`.

---

## 2. Supabase Project Setup

1. Create a Supabase project (or start local Supabase).
2. Open **SQL Editor** in your Supabase Dashboard and run:
   - `supabase/migrations/001_initial_schema.sql`
3. Verify in **Database -> Tables** that both `public.user_profiles` and `public.research_sessions` exist and have **RLS enabled**.
4. Configure **Authentication -> URL Configuration**:
   - **Site URL:** `http://localhost:8081` (for local Expo Web) or your deployed web URL.
   - **Redirect URLs** (add all that you use):
     - `http://localhost:8081/auth/callback`
     - `http://localhost:19006/auth/callback`
     - `smartbio://auth/callback`
     - `https://your-production-web-domain/auth/callback`
5. Under **Authentication -> Providers -> Email**:
   - Enable Email provider.
   - Minimum password length: `8` or higher (matches mobile validation).

---

## 3. Google OAuth Setup (Android, iOS & Web)

1. Open [Google Cloud Console](https://console.cloud.google.com/) and configure the **OAuth consent screen**.
2. Create an **OAuth 2.0 Client ID** (type: **Web application**):
   - Add Authorized redirect URI:
     - `https://<your-project-ref>.supabase.co/auth/v1/callback`
   - Copy the **Client ID** and **Client Secret**.
3. In **Supabase Dashboard -> Authentication -> Providers -> Google**:
   - Enable **Google**.
   - Paste the **Client ID** and **Client Secret**.
   - Save.
4. How the app handles redirects:
   - **Web:** Redirects to `${window.location.origin}/auth/callback`, then exchanges the PKCE code for a session.
   - **Android / iOS:** Opens an in-app browser session (`expo-web-browser`) and returns to `smartbio://auth/callback` via `expo-linking`, then exchanges the PKCE code for a session and persists tokens in `expo-secure-store`.

---

## 4. Environment Variables

### Mobile Client (`apps/mobile/.env`)
Copy `apps/mobile/.env.example` to `apps/mobile/.env`:
```env
EXPO_PUBLIC_API_URL=http://localhost:4000
EXPO_PUBLIC_SUPABASE_URL=https://your-project-ref.supabase.co
EXPO_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key
```
> On a physical Android/iOS device during local development, set `EXPO_PUBLIC_API_URL` to your computer's LAN IPv4 address (e.g., `http://192.168.1.25:4000`).

### Node.js API (`apps/api/.env`)
Copy `apps/api/.env.example` to `apps/api/.env`:
```env
PORT=4000
CORS_ORIGIN=http://localhost:8081,http://localhost:19006
SMARTBIO_ARTIFACTS_DIR=../../outputs/local
SUPABASE_URL=https://your-project-ref.supabase.co
# Optional HS256 fallback only if your Supabase project uses legacy HS256 JWTs:
# SUPABASE_JWT_SECRET=
```

---

## 5. Expo Web Export & Hosting

Build the static responsive web bundle:
```bash
npm run build:web
```
This exports into `web-build/` via `apps/mobile/app.json` (`web.output: "single"`).
Because client-side routes such as `/auth` and `/auth/callback` are handled by Expo Router, configure your static web host (Cloudflare Pages, Netlify, Vercel, Nginx) to rewrite unknown routes to `/index.html`.

---

## 6. EAS Build Profiles (`apps/mobile/eas.json`)

Install and sign in to EAS CLI if building native binaries:
```bash
npm install -g eas-cli
eas login
```
Run from `apps/mobile`:
- **Development build (with dev client):**
  ```bash
  eas build --platform android --profile development
  eas build --platform ios --profile development
  ```
- **Internal preview build (Android APK / iOS ad-hoc):**
  ```bash
  eas build --platform android --profile preview
  eas build --platform ios --profile preview
  ```
- **Production store build (Android App Bundle / iOS IPA):**
  ```bash
  eas build --platform android --profile production
  eas build --platform ios --profile production
  ```

For EAS cloud builds, configure `EXPO_PUBLIC_SUPABASE_URL`, `EXPO_PUBLIC_SUPABASE_ANON_KEY`, and `EXPO_PUBLIC_API_URL` in EAS Environment Variables (never commit `.env`).
