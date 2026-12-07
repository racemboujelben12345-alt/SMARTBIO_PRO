# SMARTBIO application architecture

SMARTBIO's product interface is a cross-platform application, not a Streamlit dashboard.

- **Mobile + responsive web:** Expo / React Native / TypeScript in `apps/mobile`
- **Backend API:** Node.js / Express / TypeScript in `apps/api`
- **Design system:** custom dark research-workbench tokens, responsive layouts, Lucide icons
- **Research engine:** existing Python package under `src/smartbio`; remains the source of scientific processing and validation logic

## Local development

Requires Node.js 20.18+ and npm 10+.

```bash
npm install
npm run dev:api
# second terminal
npm run dev:mobile
```

Open the Expo development server for Android, iOS simulator or web. Configure `EXPO_PUBLIC_API_URL` for a physical device and set `SMARTBIO_ARTIFACTS_DIR` for the API's local, read-only report inventory.

## Data and scientific boundaries

- Raw datasets and patient images remain local; do not commit them.
- The API does not accept image uploads or expose report contents in this starter.
- The interface displays missing evidence as unavailable/pending, never as a fabricated success.
- SMARTBIO remains a non-diagnostic research prototype. No clinical validation or model performance is claimed.
- The Python research pipeline is preserved; the Node API is an application layer, not a replacement for scientific algorithms.
