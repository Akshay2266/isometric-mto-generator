# Design Decisions

This document explains the rationale behind the major architecture and engineering choices in this repository.

> This is written for developers/interviewers who need to justify trade-offs, not just describe what exists.

---

## Why Next.js

- **Single UI entry point** with the App Router model.
- The frontend needs to:
  - upload a drawing (multipart/form-data)
  - display results (metadata, summary, warnings, MTO table)
  - trigger CSV download (file response)
- Next.js provides a convenient structure for serverless compatibility and a clean component hierarchy.

Implementation references:

- `frontend/src/app/page.tsx`
- `frontend/src/components/*`
- `frontend/src/services/mtoService.ts`

---

## Why FastAPI

- Backend endpoints are naturally modeled as:
  - file upload route (`POST /api/v1/extract`)
  - stateless CSV export route (`POST /api/v1/export/csv`)
  - health endpoint (`GET /api/v1/health`)
- FastAPI supports:
  - request validation via Pydantic models
  - a clean dependency-injection pattern for services
  - structured error handling via exception handlers

Implementation references:

- `backend/app/api/routes/*.py`
- `backend/app/core/handlers.py`
- `backend/app/api/router.py`

---

## Why Gemini

- Gemini is used when configured (`GEMINI_API_KEY`).
- Gemini Vision is appropriate for extracting structured engineering attributes from a drawn image.
- The project uses **structured-output mode** so the model returns JSON conforming to `RawExtraction`.

Implementation references:

- `backend/app/services/extractors/gemini.py`
- `backend/prompts/mto_extraction.py`

---

## Why Mock Mode

Mock mode exists for two primary reasons:

1. **Assessment/demo reliability**
   - The application must produce end-to-end results even when Gemini is unavailable.

2. **Honest system behavior**
   - When Gemini fails, the system falls back to mock output and clearly labels the result as mock.

Implementation references:

- `backend/app/services/extractors/mock.py`
- `backend/app/services/extractors/resilient.py`

---

## Why Layered Architecture

The backend is intentionally layered:

- Routes are thin and delegate.
- The pipeline sequences stages.
- Services encapsulate provider-specific logic (extractors) and ingest logic (upload preprocessing).
- Normalization converts raw extraction into canonical domain types.
- CSV export serializes from the canonical domain model only.

This separation yields:

- testability (normalization and export can be unit tested)
- replaceable providers (Gemini vs Mock)
- consistent output across UI and CSV

Implementation references:

- `backend/app/pipeline/extraction_pipeline.py`
- `backend/app/pipeline/stages/normalize.py`
- `backend/app/services/csv/exporter.py`

---

## Why Extractor Factory

Provider selection is centralized in one place:

- no scattered `if mock` logic across the codebase
- adding providers becomes a change to a single factory method

Implementation references:

- `backend/app/services/extractors/factory.py`

---

## Why the Validation Layer

Validation is required because:

- uploads must be safe to decode (magic-byte signature + size limits)
- model output must match schema to avoid corrupt domain logic

Upload validation occurs before preprocessing:

- `UploadValidator` performs size checks and magic-byte signature detection.

Model output validation occurs via:

- Pydantic validation into `RawExtraction`

Implementation references:

- `backend/app/services/upload/validation.py`
- `backend/app/services/extractors/gemini.py`

---

## Why Normalization

Normalization is the “don’t trust the AI” stage:

- maps loose fields to canonical domain enums
- supplies defaults
- derives companion rows for flanged joints
- clamps confidence and ensures consistent summary roll-ups

This makes the system deterministic for the final domain model.

Implementation references:

- `backend/app/pipeline/stages/normalize.py`
- domain models under `backend/app/models/mto.py`

---

## Why CSV Export

CSV export is kept server-side and deterministic:

- the frontend posts back the received canonical `MTOResult`
- backend serializes the same validated object the UI displays

This ensures:

- single source of truth
- no divergence between UI data and CSV file contents

Implementation references:

- `backend/app/api/routes/export.py`
- `backend/app/services/csv/exporter.py`

---

## Why Environment Variables

Configuration uses environment variables for:

- safe secrets injection (Gemini API key is optional)
- runtime selection of extractor mode
- consistent limits (upload size and allowed file types)
- CORS allowlist configuration

Implementation references:

- `backend/app/config/settings.py`

---

## Why Modular Folder Structure

The code organization mirrors responsibilities:

- `api/` for routes
- `services/` for extraction, upload handling, and CSV export
- `pipeline/` for orchestration and deterministic stages
- `models/` for canonical domain and validation models

This structure supports maintainability and avoids tight coupling.

---

## Why Automation Scripts

`scripts/setup.py` and `scripts/launcher.py` improve reviewer/developer experience by:

- automating installation of backend venv + dependencies
- automating frontend npm install
- starting both services with readiness checks
- auto-selecting extraction mode from `backend/.env`

These scripts do not modify application logic.

Implementation references:

- `scripts/setup.py`
- `scripts/launcher.py`

---

## Trade-offs

1. **Stateless backend export**
   - Export is implemented by posting back the `MTOResult`.
   - Trade-off: no server persistence.

2. **Mock fallback over hard failure**
   - Better demo reliability, but may reduce “strict” evaluation realism when Gemini fails.

3. **First page PDF only**
   - Simplifies preprocessing and improves runtime determinism.
   - Trade-off: multi-page documents are not fully extracted.

---

## Known Technical Limitations

- PDF preprocessing currently renders only the first page.
- Normalization uses mapping heuristics for categories/units/end types.
- Frontend loading progress is simulated rather than streaming real backend progress.

---

## Future Design Improvements

- Multi-page PDF extraction.
- Real asynchronous job handling and progress reporting.
- Additional export formats if needed.

</content>
