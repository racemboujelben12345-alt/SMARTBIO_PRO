# SMARTBIO PRO Mobile — Supabase, Google OAuth, PWA & Deployment Guide

This document explains how to configure **Supabase Authentication**, **Row Level Security (RLS)**, **Google OAuth**, the **Node.js Research API**, **Windows Desktop PWA installation**, and **Android/iOS EAS builds**.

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
   - **Site URL:** `http://localhost:8081` (for local web/PWA) or your deployed HTTPS web URL.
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
   - **Web / Windows PWA:** Redirects to `${window.location.origin}/auth/callback`, then exchanges the PKCE code for a session.
   - **Android / iOS:** Opens an in-app browser session (`expo-web-browser`) and returns to `smartbio://auth/callback` via `expo-linking`, then exchanges the PKCE code for a session and persists tokens in `expo-secure-store`.

---

## 4. Environment Variables

### Mobile / Web Client (`apps/mobile/.env`)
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

## 5. Launch Without Typing Terminal Commands (Windows Desktop App / PWA)

### Option A: Double-click local launcher
1. Double-click **`Launch-SMARTBIO-PRO.bat`** in the `SMARTBIO_PRO-mobile` folder.
2. It starts the local web app (and API if built) and opens `http://localhost:8081` in your browser automatically.

### Option B: Install SMARTBIO PRO on Windows with its own Desktop icon
Once SMARTBIO PRO is open in **Microsoft Edge** or **Google Chrome** (either from `Launch-SMARTBIO-PRO.bat` at `http://localhost:8081` or from your deployed HTTPS URL):
1. Look at the right side of the browser address bar for the **Install SMARTBIO PRO** icon (a small monitor with a downward arrow, or open browser menu `...` -> **Apps** -> **Install this site as an app**).
2. Click **Install**.
3. In the confirmation prompt, enable **Create Desktop shortcut** (or pin to Start / Taskbar).
4. SMARTBIO PRO now launches in its own standalone window directly from your Windows Desktop icon without opening a terminal.

> **Important:** If you run locally via `Launch-SMARTBIO-PRO.bat`, the local web server must be running when opening the local `http://localhost:8081` shortcut. If you deploy `web-build/` to an HTTPS static host (Cloudflare Pages, Netlify, Vercel), the installed Windows Desktop app works from anywhere without any local server.

---

## 6. Production Web Build & Hosting

Install and build the production PWA bundle from the repository root:
```bash
pnpm install --frozen-lockfile
pnpm run build:api
pnpm run build:web
pnpm run serve:web
```
- Static files are generated in `web-build/` (including `manifest.json`, `sw.js`, `favicon.png`, and `icons/`).
- Because client-side routes such as `/auth` and `/auth/callback` are handled by Expo Router, `scripts/serve-web.mjs` automatically serves `index.html` for SPA routes. On external static hosts, configure a rewrite rule for unknown paths to `/index.html`.

---

## 7. Android & iOS Builds with EAS (`apps/mobile/eas.json`)

Install and sign in to EAS CLI if building native binaries. EAS CLI is a separate global command-line tool; the project workspace remains managed by the pinned pnpm lockfile:
```bash
npm install --global eas-cli
eas login
```
Run from the repository root (`SMARTBIO_PRO-mobile`):
- **Android internal test APK (sideloadable on Android devices):**
  ```bash
  pnpm run build:android:preview
  ```
- **Android Play Store App Bundle (AAB):**
  ```bash
  pnpm run build:android:prod
  ```
- Or run directly from `apps/mobile` for iOS/development builds:
  ```bash
  eas build --platform ios --profile preview
  eas build --platform android --profile development
  ```

For EAS cloud builds, configure `EXPO_PUBLIC_SUPABASE_URL`, `EXPO_PUBLIC_SUPABASE_ANON_KEY`, and `EXPO_PUBLIC_API_URL` in EAS Environment Variables (never commit `.env`).
