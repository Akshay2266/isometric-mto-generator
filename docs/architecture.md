# docs/architecture.md

## System Overview

The application converts a piping **isometric drawing** (PNG / JPG / PDF) into a structured **Material Take-Off (MTO)** and allows the user to export the resulting MTO as CSV.

At a high level, the system is split into two deployable services:

- **Frontend (Next.js)**: Upload UI + results dashboard + CSV download.
- **Backend (FastAPI)**: Upload validation/preprocessing, AI extraction, normalization into the canonical MTO model, and CSV generation.

Internally, the backend is built as a layered pipeline:

- **API layer** delegates to the **pipeline** and **services**.
- The **pipeline** sequences:
  1. upload + preprocessing
  2. extractor factory (Gemini or Mock)
  3. deterministic normalization into the canonical domain model
- The **CSV export** serializes from the canonical domain model only (single source of truth).

---

## High-Level Architecture

```mermaid
flowchart LR
    U[User] --> F[Frontend<br/>Next.js]

    F -->|POST multipart/form-data| A[API<br/>FastAPI<br/>/api/v1/extract]

    A --> UP[UploadPipeline<br/>(validation + staging + preprocessing)]
    UP --> PP[Image/PDF preprocessing<br/>(decode + normalize)]

    PP --> FAC[Extractor Factory<br/>selects provider]
    FAC --> GE[GeminiExtractor (optional)]
    FAC --> ME[MockExtractor (default / fallback)]

    GE --> AI[Gemini Vision<br/>Structured JSON output]
    ME --> AI

    AI --> RAW[RawExtraction<br/>Pydantic-validated]
    RAW --> N[Normalization stage<br/>deterministic business rules]
    N --> MTO[MTOResult<br/>canonical domain model]

    A --> R[ExtractResponse<br/>status, mode, file metadata, result, warnings]

    F -->|POST JSON| E[API<br/>/api/v1/export/csv]
    E --> CSV[CsvExportService<br/>serializes MTOResult]
    CSV --> OUT[CSV download]
```

---

## Request Lifecycle (End-to-End)

1. **User uploads a drawing** using the frontend upload form.
2. Frontend sends a **multipart/form-data** request to:
   - `POST /api/v1/extract`
3. Backend route is intentionally thin:
   - Reads uploaded bytes
   - Delegates to the configured `ExtractionPipeline`
4. Backend `ExtractionPipeline` executes, in order:
   - **UploadPipeline.run**
     - Upload validation (magic-byte signature + limits)
     - Staging to temporary storage (bounded lifetime)
     - Preprocessing (PDF → raster images; images decoded/normalized)
   - Extractor runs on processed image
     - Gemini provider (when configured) or Mock provider
     - Provider failures are handled by the resilient wrapper (Gemini → Mock fallback)
   - Normalization converts **RawExtraction → MTOResult**
     - deterministic mapping onto enums
     - companion gasket/bolt set derivation for flanged joints
     - numbering and roll-up summary
5. Backend responds with `ExtractResponse`:
   - `status`, `mode`, processed file metadata
   - `result` (MTOResult) and `warnings`
6. Frontend renders the MTO table and summary.
7. For CSV export, frontend posts the `MTOResult` it received to:
   - `POST /api/v1/export/csv`
8. Backend exports CSV from the canonical `MTOResult` using `CsvExportService`.

---

## Backend Architecture

### API Layer

Located in `backend/app/api/`:

- `backend/app/api/router.py` registers routers under the versioned prefix.
- `backend/app/api/routes/` contains route modules:
  - `health.py`: health endpoint
  - `extract.py`: upload + extraction entry point (delegates to pipeline)
  - `export.py`: CSV endpoint (delegates to CSV service)

Key principle: routes are thin; business logic is in services/pipeline.

### Services

Located in `backend/app/services/`:

- **Upload services**
  - `backend/app/services/upload/validation.py`
  - `backend/app/services/upload/preprocessing.py`
  - `backend/app/services/upload/pipeline.py`
  - `backend/app/services/upload/storage.py`
  - `backend/app/services/upload/processed_image.py`
- **Extractors**
  - `backend/app/services/extractors/factory.py`
  - `backend/app/services/extractors/gemini.py`
  - `backend/app/services/extractors/mock.py`
  - `backend/app/services/extractors/resilient.py`
- **CSV export**
  - `backend/app/services/csv/exporter.py`

### Pipeline

Located in `backend/app/pipeline/`:

- `backend/app/pipeline/extraction_pipeline.py` orchestrates:
  - Upload + extraction + normalization
- `backend/app/pipeline/stages/normalize.py` implements:
  - deterministic normalization (no AI calls)

### Extractors

Extractors implement a provider interface (`MTOExtractor`) and return a validated raw extraction model.

- `GeminiExtractor` uses Google GenAI SDK in structured-output mode.
- `MockExtractor` returns deterministic sample extraction results.
- `ResilientExtractor` attempts primary extraction and falls back to Mock on runtime failures.

### Models

Located in `backend/app/models/`:

- Upload/response models:
  - `backend/app/models/upload.py` (e.g., `ExtractResponse`, `FileMetadata`)
  - `backend/app/models/common.py` (shared response models)
- Extraction models:
  - `backend/app/models/extraction.py` (`RawExtraction`, `RawItem`, etc.)
- Domain MTO models:
  - `backend/app/models/mto.py` (`MTOResult`, `MTOItem`, `Summary`, etc.)
- Enumerations:
  - `backend/app/models/enums.py`

### Configuration

Configured via `backend/app/config/settings.py` using `pydantic-settings`:

- Gemini key selects provider
- `FORCE_MOCK` can force mock mode (as implemented by `Settings.is_mock_mode`)

### Utilities & Core Logic

- `backend/app/core/handlers.py`: exception handlers convert domain errors to structured responses
- `backend/app/core/logging.py`: logging configuration

---

## Frontend Architecture

### Components

Located in `frontend/src/components/`:

- `upload/UploadForm.tsx`: upload UI with status states
- `results/ResultsDashboard.tsx`: orchestrates display of metadata, warnings, summary, and table
- `results/MTOTable.tsx`: table rendering
- `results/SummaryCard.tsx`: summary rendering
- `results/MetadataCard.tsx`: metadata rendering

### Hooks

- `frontend/src/hooks/useMtoGeneration.ts`
  - performs:
    - health check to determine mock-mode banner
    - extract request
    - sets UI state and warnings from `ExtractResponse`

### Services

- `frontend/src/services/apiClient.ts`: fetch helpers
- `frontend/src/services/mtoService.ts`:
  - `extractMto(file)` calls `POST /api/v1/extract`
  - `downloadCsv(result)` calls `POST /api/v1/export/csv`

### UI State Flow

A single page (`frontend/src/app/page.tsx`) renders:

- Upload section
- Results section once `result` exists
- CSV download action calling backend export endpoint

---

## AI Extraction Pipeline (Detailed Stages)

This document describes the pipeline stages in the same order as the implementation.

### 1) Upload

The frontend submits one file (multipart/form-data) to `/api/v1/extract`.

### 2) Image / PDF Preprocessing

Backend validates + preprocesses the uploaded bytes into a `ProcessedImage`:

- validation uses magic-byte signatures to confirm file type
- preprocessing scales/decodes as needed and rasterizes PDFs (implementation in upload services)

### 3) Extractor Factory

Extractor selection is centralized in:

- `backend/app/services/extractors/factory.py`

Configuration controls selection:

- Mock mode when no key is configured or when forced
- Otherwise Gemini is primary and wrapped with resiliency

### 4) Gemini Extractor

If Gemini is enabled:

- `GeminiExtractor` uses the Google GenAI SDK
- structured-output mode is enabled:
  - SDK receives `RawExtraction` as a schema
  - response MIME type is `application/json`
- parsed output is validated by Pydantic in that module

### 5) Mock Extractor

When mock mode is active:

- `MockExtractor` returns deterministic sample `RawExtraction`

### 6) Validation

Validation occurs in two key places:

- Provider stage:
  - `RawExtraction` Pydantic validation
- Normalization stage:
  - maps raw values into canonical enums/fields
  - applies business rules and defaults

### 7) Normalization

Normalization is implemented in:

- `backend/app/pipeline/stages/normalize.py`

It:

- maps categories/units/end types into domain enums
- defaults unknown values to `Unknown`
- derives gasket + bolt set for flanged joints
- assigns item numbers and recomputes `Summary`

### 8) Frontend

The frontend renders:

- metadata + summary cards
- warnings panel
- MTO table

### 9) CSV Export

The frontend exports by posting the received canonical `MTOResult` back to the backend:

- `POST /api/v1/export/csv`

Backend exports:

- uses `CsvExportService.generate(MTOResult)`
- streams CSV response

---

## Design Principles

- **Thin API routes**: FastAPI routes only parse inputs and delegate.
- **Deterministic normalization**: The “don’t trust AI” layer is pure transformation + business rules.
- **Pluggable extractors**: Gemini and Mock are interchangeable implementations.
- **Single source of truth**: CSV export is generated from the canonical `MTOResult`, not from raw AI output.
- **Fail-safe behavior**: When Gemini fails at runtime, resilient fallback ensures successful end-to-end demo.

---

## Error Handling

Backend uses global exception handlers to translate domain exceptions into structured API responses (see `backend/app/core/handlers.py`). Provider failures do not crash the process:

- Gemini failures raise domain `ExtractionError`
- Resilient wrapper catches and falls back to Mock while reporting warnings.

---

## Scalability

Within the current implementation scope:

- The pipeline is in-memory and stateless for each request (no persistence layer).
- CSV export is stateless and synchronous.

Future scalability improvements (explicitly future) could include job queues and persistence, but the current system intentionally avoids that complexity.

---

## Future Architecture Improvements

This section documents **explicit future** changes that are not currently implemented in the codebase (and therefore are described as roadmap items only).

### 1) Multi-page PDF extraction

Current preprocessing renders the **first page** only. A future enhancement is to rasterize all pages and either:

- run extraction per page and merge results, or
- stitch pages into a single multi-page extraction input.

### 2) Real upload progress

The current frontend progress indicator is simulated in `useMtoGeneration.ts`. A future change would:

- stream or poll backend preprocessing progress and reflect true values in the UI.

### 3) Job-based processing

`ExtractResponse` is already designed to be forward-compatible with an asynchronous/job-based contract (the response model includes a nullable `result` field). A future enhancement would introduce:

- a job ID
- background processing
- `GET`/`WS` endpoints for status updates
- a `GET .../csv` endpoint for job export

### 4) Provider expansion and better fallback policies

The current extractor selection supports Gemini + Mock and uses `ResilientExtractor` for fallback. Future work could include:

- additional providers behind the same `MTOExtractor` interface
- configurable fallback strategy (e.g., retry once before fallback)

### 5) Richer normalization rules

Normalization is deterministic today and includes derived gasket + bolt-set rows for flanged joints. Future enhancements could:

- infer more companion parts based on additional observed joint patterns
- add normalization warnings for inconsistent or missing engineering attributes
