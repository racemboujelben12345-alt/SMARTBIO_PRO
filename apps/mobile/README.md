# SMARTBIO mobile client

Cross-platform mobile application built with Expo, React Native and TypeScript. The same application targets Android, iOS and the web.

## Run

From the repository root:

```bash
npm install
npm run dev:api
```

In a second terminal:

```bash
npm run dev:mobile
```

Use the Expo CLI to open Android, iOS or web. For a physical phone, set `EXPO_PUBLIC_API_URL` to the development computer's LAN IP and port 4000 (not `localhost`).

## Design and navigation

- Dark research-workbench visual system with teal signal accents
- Responsive layouts for phone, tablet and browser widths
- Home, Capture, Research, Quality and Profile tabs
- Lucide iconography and reusable color/radius tokens

## Current implementation boundary

This is the first application shell. Camera capture, secure authentication, ROI drawing, model inference and patient-level data workflows are not wired yet. The API currently exposes health and a local artifact inventory summary only. No clinical estimates or fabricated research metrics are shown.
