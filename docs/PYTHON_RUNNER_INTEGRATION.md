# SMARTBIO_PRO — Local Python quality runner

**Status:** initial API-to-Python bridge, opt-in and non-diagnostic.

## What this adds

The authenticated API endpoint `POST /api/v1/research/quality/run` invokes the existing Python CLI command:

```bash
python -m smartbio.cli quality --images <configured-folder> \
  --config configs/quality_gate/njn_v1.yaml \
  --output outputs/local/quality-runs/<generated-run-id>
```

The request body is intentionally ignored. The caller cannot supply an image path, output path, configuration path, executable, or shell command. The API host operator configures the input folder in the API server environment.

The endpoint is disabled unless `SMARTBIO_QUALITY_INPUT_DIR` is explicitly configured. It remains protected by the existing Supabase JWT middleware. Concurrent quality runs are rejected with HTTP 409.

## Local opt-in configuration

In `apps/api/.env`, set:

```env
SMARTBIO_QUALITY_INPUT_DIR=../../outputs/quality-input
SMARTBIO_PYTHON_EXECUTABLE=python
SMARTBIO_PYTHON_TIMEOUT_MS=180000
SMARTBIO_ARTIFACTS_DIR=../../outputs/local
```

Create the configured folder and place only synthetic/demo images in it for the initial software check. The directory is resolved by the API process on the PC. A phone-local `file://` URI is not a valid input path.

The runner invokes Python with an argument array and `shell: false`. The child process receives a minimal environment: it does not inherit Supabase URLs, JWT secrets, access tokens, or other application environment variables. The repository's `src` directory is placed on `PYTHONPATH`.

Input guardrails:
- maximum nesting depth: 8 directories;
- maximum image count: 250 per run;
- maximum file size: 25 MB per image;
- maximum total image bytes: 256 MB;
- symbolic links inside the configured folder are refused;
- input and output folders must not overlap;
- default process timeout: 3 minutes; allowed range: 1–15 minutes.

Each run receives a fresh UUID output directory under `SMARTBIO_ARTIFACTS_DIR/quality-runs/`. Existing output is never overwritten. Failed or timed-out runs remove only their own generated temporary output directory.

## API response contract

A successful response contains:
- a generated `runId`;
- `status: completed`;
- aggregate record count and PASS / REVIEW / FAIL counts and rates;
- the fixed artifact names `quality.csv` and `summary.json`.

Per-image rows, file paths, image bytes, patient identifiers, and CSV contents are not returned by this endpoint. The existing artifact inventory continues to expose metadata only.

## Scientific and privacy boundaries

This bridge runs the **global image engineering audit** in `smartbio.quality`. It does not run anatomical ROI validation, optical feature extraction, hemoglobin estimation, bilirubin estimation, model inference, or clinical validation.

The current `njn_v1.yaml` thresholds are explicitly documented in the threshold-provenance registry as having unestablished provenance and not being suitable for freezing as scientific decision thresholds. A PASS / REVIEW / FAIL is therefore a software audit status only, not proof of biomedical image quality or clinical suitability.

The API still does not accept mobile image uploads. No image is uploaded to Supabase. To test with a phone capture later, a separate, explicit local-transfer and consent design is required; this bridge does not silently change the mobile privacy statement.

## Tests

- `apps/api/test/python-runner.test.ts` verifies the command contract, shell-disabled execution, minimal child environment, opt-in configuration, and cleanup after failure.
- `tests/test_quality_cli_synthetic.py` runs the real Python CLI on a generated checkerboard BMP, checks the aggregate JSON and CSV, and confirms the source image SHA-256 remains unchanged.
- The existing API test suite verifies that the endpoint remains disabled when no local input folder is configured.

Passing these tests establishes software behavior on synthetic data only. It does not establish clinical validity or threshold validity.
