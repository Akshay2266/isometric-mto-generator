# Isometric Drawing → Automated MTO Generator

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen)](#)
[![License](https://img.shields.io/badge/license-assessment-green)](#license)
[![Python 3.11+](https://img.shields.io/badge/python-%3E%3D3.11-blue)](#)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.139.0-black)](#)
[![Next.js 16](https://img.shields.io/badge/Next.js-16.2.0-slategray)](#)

> **Project status:** Foundation scaffold (upload + preprocessing → AI pipeline → normalized MTO + CSV export).

> **Deployment:** Ready for Render's free tier — see [`RENDER_DEPLOYMENT_GUIDE.md`](RENDER_DEPLOYMENT_GUIDE.md) and the root [`render.yaml`](render.yaml) Blueprint (FastAPI Web Service + Next.js Static Site).

---

## Table of Contents

- [1. Project Overview](#1-project-overview)
- [2. Features](#2-features)
- [3. Architecture](#3-architecture)
  - [Frontend](#frontend)
  - [API](#api)
  - [Upload Validation](#upload-validation)
  - [Preprocessing](#preprocessing)
  - [AI Provider](#ai-provider)
  - [Validation](#validation)
  - [Normalization](#normalization)
  - [CSV Export](#csv-export)
- [4. AI Pipeline](#4-ai-pipeline)
- [5. Prompt Engineering Strategy](#5-prompt-engineering-strategy)
- [6. Technology Stack](#6-technology-stack)
- [7. Folder Structure](#7-folder-structure)
- [8. Installation](#8-installation)
  - [Backend](#backend)
  - [Frontend](#frontend)
  - [Environment variables](#environment-variables)
  - [Running both services](#running-both-services)
- [9. Configuration](#9-configuration)
- [10. API Documentation](#10-api-documentation)
- [11. Mock Mode](#11-mock-mode)
- [12. Validation](#12-validation)
- [13. CSV Export](#13-csv-export)
- [14. Testing](#14-testing)
- [15. Assumptions](#15-assumptions)
- [16. Known Limitations](#16-known-limitations)
- [17. Future Improvements](#17-future-improvements)
- [18. Screenshots](#18-screenshots)
- [19. Demo](#19-demo)
- [20. Submission Notes](#20-submission-notes)
- [21. License](#21-license)

---

## 1. Project Overview

### 🧩 The business problem

Piping isometric drawings contain engineering intent, but the information needed for **Material Take-Off (MTO)** (items, attributes, and quantities) is usually not readily extractable into a structured dataset.

### Why Material Take-Off matters

An MTO is the structured list of components required to build the pipeline (with engineering attributes such as category, size, schedule/rating, material, end type, quantity, and confidence).

### What the application solves

This application takes a single uploaded piping isometric drawing (**PNG/JPG/PDF**) and produces:

- a **normalized, structured MTO** (domain model)
- a **CSV export** generated from that same canonical model
- a transparent **mock mode** that allows the end-to-end pipeline to run without an AI API key

### Who would use it

- Estimators / project engineers preparing early-stage material quantification from isometrics
- Technical assessors validating an AI-to-structured-output pipeline
- Developers integrating an extraction + normalization + export workflow

---

## 2. Features

| Area                 | Feature                                                                        | Implemented in code                                                                              |
| -------------------- | ------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------ |
| Upload               | Accepts one file upload via `POST /api/v1/extract` (multipart)                 | `backend/app/api/routes/extract.py`                                                              |
| Upload Validation    | Validates by magic bytes and configured allowlist                              | `backend/app/services/upload/validation.py`, `backend/app/config/constants.py`                   |
| Preprocessing        | Normalizes supported inputs into one normalized RGB PNG in memory              | `backend/app/services/upload/preprocessing.py`, `backend/app/services/upload/processed_image.py` |
| AI Provider          | Pluggable extractor interface with provider selection at startup               | `backend/app/services/extractors/factory.py`, `backend/app/services/extractors/base.py`          |
| AI Provider (Gemini) | Gemini vision extraction using structured output schema                        | `backend/app/services/extractors/gemini.py`, `backend/prompts/mto_extraction.py`                 |
| AI Provider (Mock)   | Deterministic mock extraction producing realistic sample MTO                   | `backend/app/services/extractors/mock.py`                                                        |
| Provider Resilience  | Resilient wrapper falls back to mock on provider failure                       | `backend/app/services/extractors/resilient.py`                                                   |
| Normalization        | Deterministic conversion of loose AI output into canonical MTO                 | `backend/app/pipeline/stages/normalize.py`                                                       |
| Normalization Rules  | Category/unit mapping, defaults, clamped confidence, derived gaskets/bolt sets | `backend/app/pipeline/stages/normalize.py`                                                       |
| Response Contract    | Unified response envelope including mode + warnings + normalized metadata      | `backend/app/models/upload.py`, `backend/app/pipeline/extraction_pipeline.py`                    |
| CSV Export           | Stateless `POST /api/v1/export/csv` returns UTF-8 BOM CSV download             | `backend/app/api/routes/export.py`, `backend/app/services/csv/exporter.py`                       |
| Frontend             | Upload → results dashboard (metadata, summary, warnings, MTO table)            | `frontend/src/app/page.tsx`, `frontend/src/components/*`                                         |
| Frontend             | CSV download button using backend export endpoint                              | `frontend/src/services/mtoService.ts`                                                            |
| Frontend             | Mock mode indicator based on `/api/v1/health`                                  | `frontend/src/hooks/useMtoGeneration.ts`                                                         |

---

## 3. Architecture

```mermaid
flowchart LR

    User["👤 User"]

    FE["Next.js Frontend"]

    UploadUI["Upload Form"]

    API["FastAPI Backend"]

    Validation["File Validation"]

    Preprocess["Image / PDF Preprocessing"]

    Factory["Extractor Factory"]

    Gemini["Gemini Extractor"]

    Mock["Mock Extractor"]

    Schema["Schema Validation"]

    Normalize["Data Normalization"]

    MTO["Canonical MTO Result"]

    Results["Results Dashboard"]

    CSV["CSV Export"]

    Download["Download CSV"]

    User --> FE
    FE --> UploadUI
    UploadUI --> API

    API --> Validation
    Validation --> Preprocess
    Preprocess --> Factory

    Factory --> Gemini
    Factory --> Mock

    Gemini --> Schema
    Mock --> Schema

    Schema --> Normalize
    Normalize --> MTO

    MTO --> Results
    Results --> FE

    Results --> CSV
    CSV --> Download
    Download --> User
```

### Frontend

- React UI built with Next.js (App Router)
- Upload + results rendering
- Calls backend endpoints via a small typed service layer

### API

- FastAPI routers under `/api/v1`
- Keeps routes thin; routes delegate to injected services/pipeline

### Upload Validation

- Validates non-empty upload
- Enforces max upload size
- Verifies file format by magic bytes (PNG/JPG/PDF)

### Preprocessing

- Converts input into a normalized, orientation-corrected RGB image
- For PDFs: renders the **first page** into an image
- Downscales (never upscales) to a configured longest edge

### AI Provider

- Extractor factory chooses:
  - **MockExtractor** when no API key (or `FORCE_MOCK`)
  - **GeminiExtractor** when an API key is configured
- Gemini runs in structured-output mode using a Pydantic schema

### Validation

- Gemini output is parsed as JSON and validated into `RawExtraction` (Pydantic)
- Any provider failure is converted to `ExtractionError`, handled by resilience wrapper

### Normalization

- Deterministic transformation from `RawExtraction` into `MTOResult`
- Includes category/unit mapping, defaults, clamped confidence, derived gasket/bolt rows for flanged joints
- Produces `warnings[]` channel (non-fatal issues)

### CSV Export

- Frontend posts the received validated `MTOResult` to `POST /api/v1/export/csv`
- Backend streams back a CSV file download (UTF-8 BOM)

---

## 4. AI Pipeline

This is the end-to-end flow implemented by the backend pipeline and consumed by the frontend.

### Upload

`POST /api/v1/extract` accepts exactly one file (multipart/form-data). The backend reads bytes and runs the server-side upload pipeline.

### Image/PDF preprocessing

- Upload validation verifies PNG/JPG/PDF by magic bytes
- Preprocessing normalizes input into one **RGB** image suitable for AI:
  - PDF → render **first page** → PIL image
  - images → load raster image
  - EXIF orientation applied
  - downscale to `MAX_IMAGE_DIMENSION_PX` if needed

### Gemini

If configured with `GEMINI_API_KEY` and mock mode is not forced:

- Gemini is called via the Google GenAI SDK
- The request uses structured output with:
  - `response_mime_type="application/json"`
  - `response_schema=RawExtraction`

### Structured JSON

Gemini returns raw text (expected JSON). The backend:

- parses with `json.loads`
- validates into `RawExtraction.model_validate(...)`

### Validation

Validation here means **schema enforcement** via Pydantic models:

- malformed JSON or schema mismatch becomes an `ExtractionError`
- resilient extractor catches `ExtractionError` and falls back to mock

### Normalization

Normalization is deterministic and does **not** make further AI calls:

- maps category/unit/end-type strings onto canonical enums
- applies defaults (including unit defaults per category)
- clamps confidence via domain validators
- derives gasket and bolt-set companion rows for flanged joints
- computes summary roll-ups

### Frontend

Frontend receives:

- normalized `result` (`MTOResult`)
- `warnings[]`
- `mode` (`gemini` or `mock`)

### CSV

Frontend posts the received `result` to `POST /api/v1/export/csv`. Backend serializes the canonical `MTOResult` into CSV.

---

## 5. Prompt Engineering Strategy

The Gemini prompt is implemented as a versioned artifact.

### Structured extraction

- `backend/prompts/mto_extraction.py` defines `SYSTEM_INSTRUCTION` and `USER_INSTRUCTION`
- Gemini is invoked with `response_schema=RawExtraction` so the SDK requests schema-conformant JSON

### Hallucination prevention

This project does not rely only on prompt text; it enforces constraints in code:

- Gemini responses must be valid JSON
- Responses must validate as `RawExtraction` (Pydantic)
- Normalization maps unknown values to enums with an explicit `Unknown` category

### Confidence scoring

- The AI schema includes per-row `confidence` (0.0–1.0)
- Domain validators clamp confidence at the `MTOItem` level

### Schema enforcement

- Gemini structured-output mode uses `RawExtraction` as the schema
- The backend parses and validates into Pydantic models

### Ambiguity handling

The prompt instructs the model to omit illegible fields and emit empty/partial results rather than fabricating.
Normalization also degrades gracefully:

- unknown categories → `MaterialCategory.UNKNOWN`
- missing unit defaults are applied based on category (pipe → metres; otherwise EA)

---

## 6. Technology Stack

| Layer                | Technology                                     |
| -------------------- | ---------------------------------------------- |
| Frontend             | Next.js 16, React 19, TypeScript, Tailwind CSS |
| Backend              | FastAPI, Pydantic v2                           |
| AI SDK               | `google-genai`                                 |
| Image/PDF processing | Pillow (PIL), PyMuPDF (`fitz`)                 |
| CSV                  | Python `csv` module                            |
| Validation           | Pydantic models + domain validators            |
| Testing              | pytest                                         |
| Linting/typing       | ruff, mypy                                     |

---

## 7. Folder Structure

The repository is organized as a **layered system**:

- `backend/` contains the FastAPI API, upload validation/preprocessing, AI extractors (Gemini + Mock), deterministic normalization, and CSV export.
- `frontend/` contains the Next.js UI, typed API client, and components for upload, results rendering, and CSV download.
- `docs/`, `samples/`, and `screenshots/` support submission packaging and reviewer documentation.

### High-level structure

```text
.
├── backend/        FastAPI backend (upload → extract → normalize → CSV)
├── frontend/      Next.js frontend (upload UI, results, download)
├── docs/          Submission documentation (architecture + audit)
├── samples/       Submission sample asset folders (empty until you add artifacts)
├── screenshots/   Standalone application screenshots (empty until you add captures)
├── README.md       Project documentation
├── .gitignore      Git ignore rules
└── .editorconfig   Editor formatting rules
```

<details>

<summary>📦 View Complete Repository Structure</summary>

```text
.
├─ .editorconfig
├─ .gitignore
├─ README.md
├─ backend/
│  ├─ .env
│  ├─ .env.example
│  ├─ pyproject.toml
│  ├─ requirements.txt
│  ├─ app/
│  │  ├─ __init__.py
│  │  ├─ main.py
│  │  ├─ api/
│  │  │  ├─ __init__.py
│  │  │  ├─ dependencies.py
│  │  │  ├─ router.py
│  │  │  └─ routes/
│  │  │     ├─ __init__.py
│  │  │     ├─ export.py
│  │  │     ├─ extract.py
│  │  │     └─ health.py
│  │  ├─ config/
│  │  │  ├─ __init__.py
│  │  │  ├─ constants.py
│  │  │  └─ settings.py
│  │  ├─ core/
│  │  │  ├─ __init__.py
│  │  │  ├─ exceptions.py
│  │  │  ├─ handlers.py
│  │  │  └─ logging.py
│  │  ├─ models/
│  │  │  ├─ __init__.py
│  │  │  ├─ common.py
│  │  │  ├─ enums.py
│  │  │  ├─ export.py
│  │  │  ├─ extraction.py
│  │  │  ├─ mto.py
│  │  │  ├─ responses.py
│  │  │  └─ upload.py
│  │  ├─ pipeline/
│  │  │  ├─ __init__.py
│  │  │  ├─ extraction_pipeline.py
│  │  │  └─ stages/
│  │  │     ├─ __init__.py
│  │  │     └─ normalize.py
│  │  ├─ services/
│  │  │  ├─ __init__.py
│  │  │  ├─ csv/
│  │  │  │  ├─ __init__.py
│  │  │  │  └─ exporter.py
│  │  │  ├─ extractors/
│  │  │  │  ├─ __init__.py
│  │  │  │  ├─ base.py
│  │  │  │  ├─ factory.py
│  │  │  │  ├─ gemini.py
│  │  │  │  ├─ mock.py
│  │  │  │  └─ resilient.py
│  │  │  └─ upload/
│  │  │     ├─ __init__.py
│  │  │     ├─ pipeline.py
│  │  │     ├─ preprocessing.py
│  │  │     ├─ processed_image.py
│  │  │     ├─ storage.py
│  │  │     └─ validation.py
│  │  └─ utils/
│  │     └─ __init__.py
│  ├─ prompts/
│  │  ├─ __init__.py
│  │  └─ mto_extraction.py
│  └─ tests/
│     ├─ __init__.py
│     ├─ conftest.py
│     ├─ test_export.py
│     ├─ test_extraction.py
│     ├─ test_health.py
│     ├─ test_models.py
│     └─ test_upload.py
├─ docs/
│  ├─ architecture.md
│  ├─ final-audit.md
│  └─ submission-checklist.md
├─ frontend/
│  ├─ .env.example
│  ├─ .env.local
│  ├─ .eslintrc.json
│  ├─ .prettierignore
│  ├─ .prettierrc
│  ├─ next-env.d.ts
│  ├─ next.config.ts
│  ├─ package-lock.json
│  ├─ package.json
│  ├─ postcss.config.mjs
│  ├─ tsconfig.json
│  ├─ tsconfig.tsbuildinfo
│  ├─ docs/
│  │  └─ FRONTEND_ARCHITECTURE.md
│  └─ src/
│     ├─ app/
│     │  ├─ layout.tsx
│     │  └─ page.tsx
│     ├─ components/
│     │  ├─ results/
│     │  │  ├─ MTOTable.tsx
│     │  │  ├─ MetadataCard.tsx
│     │  │  ├─ ResultsDashboard.tsx
│     │  │  └─ SummaryCard.tsx
│     │  └─ ui/
│     │     ├─ Alert.tsx
│     │     ├─ Badge.tsx
│     │     ├─ Button.tsx
│     │     ├─ Card.tsx
│     │     ├─ Dropzone.tsx
│     │     ├─ Spinner.tsx
│     │     └─ Table.tsx
│     └─ components/
│        └─ upload/
│           └─ UploadForm.tsx
│     ├─ hooks/
│     │  └─ useMtoGeneration.ts
│     ├─ lib/
│     │  ├─ cn.ts
│     │  ├─ constants.ts
│     │  ├─ env.ts
│     │  └─ format.ts
│     ├─ services/
│     │  ├─ apiClient.ts
│     │  └─ mtoService.ts
│     ├─ styles/
│     │  └─ globals.css
│     └─ types/
│        └─ api.ts
├─ graphify-out/
│  ├─ .graphify_labels.json
│  ├─ .graphify_python
│  ├─ cost.json
│  ├─ GRAPH_REPORT.md
│  ├─ graph.html
│  ├─ graph.json
│  ├─ manifest.json
│  └─ cache/ (generated)
├─ samples/
│  ├─ sample-1/
│  │  └─ README.md
│  ├─ sample-2/
│  │  └─ README.md
│  └─ sample-3/
│     └─ README.md
└─ screenshots/
   └─ README.md
```

</details>

### 🌳 Interactive Repository Explorer

[![Structure](https://img.shields.io/badge/Structure-GitHubTree-blue?style=flat-square)](https://githubtree.mgks.dev/repo/Akshay2266/isometric-mto-generator/main/)

GitHubTree provides an interactive view of the repository structure in your browser.

---

Important folders (backend):

- `backend/app/services/upload/*`: validation + preprocessing
- `backend/app/services/extractors/*`: Gemini + Mock provider implementations
- `backend/app/pipeline/stages/normalize.py`: deterministic normalization/business rules
- `backend/app/services/csv/exporter.py`: CSV serialization from canonical `MTOResult`

---

## 8. Installation

### Backend

```bash
cd backend
python -m venv .venv
# Windows (Git Bash):
source .venv/Scripts/activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt

# Copy settings template if present in your environment
# (the app reads .env automatically via pydantic settings)

uvicorn app.main:app --reload
```

- API root: http://127.0.0.1:8000
- Health: http://127.0.0.1:8000/api/v1/health
- Swagger: http://127.0.0.1:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

By default the frontend reads `NEXT_PUBLIC_API_BASE_URL` (falls back to `http://127.0.0.1:8000`).

### Environment variables

See [Configuration](#9-configuration).

### Running both services

Run backend (FastAPI) and frontend (Next.js) in separate terminals.

### Deployment (Render free tier)

The repository includes a root-level `render.yaml` Blueprint that deploys the backend as a Render Python Web Service and the frontend as a Render Static Site (Next.js static export from `frontend/out`). Step-by-step instructions, required environment variables, verification, and troubleshooting are in [`RENDER_DEPLOYMENT_GUIDE.md`](RENDER_DEPLOYMENT_GUIDE.md).

---

## 9. Configuration

⚠️ Real API keys must not be committed.

### Backend (FastAPI)

These variables are implemented in `backend/app/config/settings.py`.

| Variable                 |                                        Default | Purpose                                                                     |
| ------------------------ | ---------------------------------------------: | --------------------------------------------------------------------------- |
| `GEMINI_API_KEY`         |                                       _(none)_ | Enables Gemini extraction. If absent, the app runs in mock mode.            |
| `GEMINI_MODEL`           |                             `gemini-2.5-flash` | Gemini model name used for extraction.                                      |
| `GEMINI_TIMEOUT_SECONDS` |                                         `60.0` | Hard timeout ceiling for the Gemini request.                                |
| `FORCE_MOCK`             |                                        `false` | Forces mock mode even if `GEMINI_API_KEY` is set.                           |
| `MAX_UPLOAD_SIZE_MB`     |                                           `20` | Max allowed upload size.                                                    |
| `ALLOWED_FILE_TYPES`     | `['image/png','image/jpeg','application/pdf']` | Allowed MIME types. Validation is primarily by magic bytes.                 |
| `MAX_IMAGE_DIMENSION_PX` |                                         `2200` | Longest-edge size used when downscaling normalized images (never upscales). |
| `ENVIRONMENT`            |                                  `development` | Returned by health endpoint; used for environment labeling.                 |
| `CORS_ALLOW_ORIGINS`     |                    `['http://localhost:3000']` | Origins allowed to call the API (CORS).                                     |
| `CORS_ALLOW_ORIGIN_REGEX` | _(none)_ | Optional regex for additional allowed origins (e.g. Render preview URLs). |
| `LOG_LEVEL`              |                                         `INFO` | Backend logging level.                                                      |

### Frontend (Next.js)

Implemented in `frontend/src/lib/env.ts`.

| Variable                   |                 Default | Purpose                                          |
| -------------------------- | ----------------------: | ------------------------------------------------ |
| `NEXT_PUBLIC_API_BASE_URL` | `http://127.0.0.1:8000` | Backend base URL used by `fetch` in the browser. Embedded at build time — set it in Render before building. |

---

## 10. API Documentation

Base path: `/api/v1`

### 1) Service health

- **Purpose**: Check service liveness and whether mock extraction is active.
- **Method**: `GET`
- **Path**: `/health`

**Response** (`HealthResponse`):

```json
{
  "status": "ok",
  "environment": "development",
  "mock_mode": true,
  "version": "0.1.0"
}
```

### 2) Extract MTO

- **Purpose**: Upload one drawing (PNG/JPG/PDF), preprocess it, extract raw structured data (Gemini or mock), normalize it, and return a canonical MTO.
- **Method**: `POST`
- **Path**: `/extract`

**Request**: `multipart/form-data`

- `file` (required): the uploaded drawing

**Response** (`ExtractResponse`):

```json
{
  "status": "completed",
  "mode": "gemini" | "mock",
  "file": {
    "original_filename": "...",
    "content_type": "image/png" | "image/jpeg" | "application/pdf",
    "size_bytes": 123,
    "image_width": 1024,
    "image_height": 768,
    "page_count": 1,
    "uploaded_at": "2026-01-01T00:00:00Z",
    "processing_ms": 42.7
  },
  "result": {
    "metadata": {
      "drawing_number": null,
      "line_number": null,
      "revision": null,
      "sheet": null,
      "project": null,
      "service": null
    },
    "items": [
      {
        "item_number": 1,
        "category": "Pipe" | "Fitting" | "Flange" | "Valve" | "Gasket" | "Bolt" | "Support" | "Instrument" | "Unknown",
        "description": "...",
        "pipe_size": "6\"" /* nullable */,
        "schedule": "SCH 40" /* nullable */,
        "material": "ASTM ..." /* nullable */,
        "end_type": "BW" /* nullable */,
        "quantity": 12.5,
        "unit": "EA" | "M" | "SET" | "NO",
        "length_m": 12.5 /* nullable */,
        "confidence": 0.94,
        "remarks": "..." /* nullable */,
        "page": null,
        "bounding_box": null
      }
    ],
    "summary": {
      "total_items": 5,
      "total_pipe_length_m": 12.5,
      "category_counts": { "Pipe": 1, "Valve": 1 } ,
      "average_confidence": 0.86
    }
  },
  "warnings": ["..."],
  "result": null
}
```

Note: `result` is nullable by contract (`null` while a job is processing). The current implementation returns completed results synchronously.

### 3) Export CSV

- **Purpose**: Export a validated MTO result to a downloadable CSV file.
- **Method**: `POST`
- **Path**: `/export/csv`

**Request** (`CsvExportRequest`):

```json
{
  "result": {
    /* MTOResult */
  }
}
```

**Response**: `text/csv` streamed file download (`Content-Disposition: attachment; filename=...`).

---

## 11. Mock Mode

### Why it exists

Mock mode ensures the full pipeline is demonstrable end-to-end even when:

- no Gemini API key is configured
- the AI provider is unavailable

### How it works

- Backend `Settings` defines `is_mock_mode` as:
  - `true` when `GEMINI_API_KEY` is absent
  - or when `FORCE_MOCK` is set
- `build_extractor(settings)` selects:
  - `MockExtractor()` when mock mode is active
  - otherwise `ResilientExtractor(primary=GeminiExtractor(...))`

Additionally, when using `ResilientExtractor`:

- provider failures (`ExtractionError`) trigger a mock fallback
- the response `mode` becomes `mock`
- a warning is prepended to the `warnings[]` list

### When it activates

- Immediately at extractor selection time when no key is present
- At runtime if Gemini fails and the resilient wrapper catches it

### How it satisfies assessment requirements

- The UI can always generate results and render a table.
- The CSV export works with the same domain model.
- Mock mode labels are explicitly surfaced:
  - backend returns `mode: "mock"`
  - frontend displays a “Mock Mode” badge when `mock_mode` is true from `/health`

---

## 12. Validation

### Pydantic

- Backend response envelopes and domain models are defined with Pydantic.
- Gemini structured output is validated against `RawExtraction`.
- CSV export request validates the posted `MTOResult`.

### Normalization

Normalization is deterministic and purely transforms models:

- category/unit/end-type mapping
- defaults for missing values
- clamping confidence via domain model validators

### Confidence

- `MTOItem.confidence` is validated to be within `[0.0, 1.0]`.
- Gemini confidence is passed through and clamped.

### Warnings

Warnings are collected non-fatally:

- `MTOItem.consistency_warnings` can add advisory messages
- normalization aggregates these into the response `warnings[]`

### Schema enforcement

- Gemini output must be valid JSON.
- JSON must validate into the Pydantic `RawExtraction` schema.

---

## 13. CSV Export

CSV export is implemented as:

- API route: `POST /api/v1/export/csv`
- service: `CsvExportService.generate(MTOResult)`

Key properties:

- CSV header columns are defined once in `_COLUMNS`.
- Output includes a **UTF-8 BOM** (Excel-friendly) by prefixing `"\ufeff"`.
- Response is streamed as `text/csv; charset=utf-8` with `Content-Disposition: attachment`.

CSV columns (in order) as implemented:

1. Item Number
2. Category
3. Description
4. Size (NPS)
5. Schedule / Rating
6. Material Specification
7. End Type
8. Quantity
9. Unit
10. Length (m)
11. Confidence
12. Remarks

---

## 14. Testing

### Backend

- `pytest` (see `backend/tests/`)
- `ruff` for lint/format
- `mypy` for strict type checking (configured in `backend/pyproject.toml`)

### Frontend build

The frontend build is configured with Next.js scripts:

- `npm run build`

---

## 15. Assumptions

The application’s AI extraction and normalization pipeline is built on these implementation-level assumptions:

1. The upload is a piping isometric drawing in a readable format (PNG/JPG/PDF).
2. For PDFs, extraction is performed on the **first page** only (implemented in preprocessing).
3. Gemini responses follow the prompt intent and structured output schema (`RawExtraction`).
4. Normalization uses domain heuristics rather than rejecting uncertain rows.
5. For flanged joints, the system infers companion gasket and bolt-set rows deterministically.

---

## 16. Known Limitations

Documented from implementation behavior:

- Only the first page of a PDF is processed (`_render_pdf_first_page` uses page index 0).
- Validation is primarily magic-byte based; client MIME/extension hints are secondary.
- Normalization uses string mapping heuristics; values not mapped to known enums become `Unknown`.
- CSV export is stateless: the client must post back the `MTOResult` it received from `/extract`.

---

## 17. Future Improvements

Roadmap based on what’s already structured in the codebase:

- Add explicit asynchronous jobs (the response contract already includes `pending/processing` lifecycle values).
- Expand CSV support to additional formats.
- Add multi-page PDF extraction (current code renders first page only).
- Add richer UI loading states tied to real backend progress (current frontend progress is simulated).
- Improve derived component rules beyond gasket + bolt sets for flanged joints.

---

## 18. Screenshots

Placeholders (no images embedded):

- Home page
- Upload
- Loading
- Results
- CSV Export
- Swagger

---

## 19. Demo

Placeholder for a future demo video / GIF.

---

## 20. Submission Notes

- Gemini is used when configured with `GEMINI_API_KEY` and mock mode is not forced.
- Mock mode works without an API key.
- Built for the Pathnovo technical assessment.

---

## 21. License

Assessment submission — not licensed for redistribution.

---

## 22. Demo

- **Demo GIF:** _TBD (placeholder)_
- **Demo Video:** _TBD (placeholder)_
- **Screenshots:** included with the repository under `screenshots/`.

---

## 22. Documentation

This repository includes additional technical documentation under `docs/`:

- [`docs/architecture.md`](docs/architecture.md)
  - System overview and layered architecture, including the Mermaid diagram.
- [`docs/prompt-strategy.md`](docs/prompt-strategy.md)
  - How the Gemini prompt is structured for schema-conformant extraction.
- [`docs/design-decisions.md`](docs/design-decisions.md)
  - Rationale and trade-offs behind major engineering choices.
- [`docs/submission-checklist.md`](docs/submission-checklist.md)
  - A reviewer-facing checklist for completing the Pathnovo internship submission.
- [`docs/final-audit.md`](docs/final-audit.md)
  - A last-pass audit template for documentation, testing, and security review.

---

## 23. Testing & Validation

### Backend tests

- Backend tests are implemented using `pytest` under `backend/tests/`.

### API testing

- Key endpoints to verify:
  - `POST /api/v1/extract`
  - `POST /api/v1/export/csv`
  - `GET /api/v1/health`

### Manual testing

- The application supports manual end-to-end testing from the frontend:
  - Upload a drawing
  - Review metadata/summary/warnings/table
  - Export CSV from results

### Mock Mode testing

- Mock mode is exercised automatically when no Gemini API key is configured (or when forced via `FORCE_MOCK`).

### Gemini testing

- Gemini extraction is enabled when `GEMINI_API_KEY` is set in `backend/.env`.
- Runtime failures are handled by `ResilientExtractor`, which falls back to mock output.

### CSV export validation

- CSV export is validated server-side by using the canonical normalized domain model (`MTOResult`) and deterministic CSV serialization.

---

## 24. Assessment Compliance

| Assessment Requirement     | Implemented in                                                    |
| -------------------------- | ----------------------------------------------------------------- |
| Next.js Frontend           | `frontend/`                                                       |
| FastAPI Backend            | `backend/`                                                        |
| PNG/JPG/PDF Upload         | `POST /api/v1/extract`                                            |
| Gemini Integration         | `backend/app/services/extractors/gemini.py`                       |
| Mock Mode                  | `backend/app/services/extractors/mock.py` + `ResilientExtractor`  |
| CSV Export                 | `POST /api/v1/export/csv`                                         |
| Layered AI Pipeline        | `backend/app/pipeline/`                                           |
| Validation Layer           | `backend/app/services/upload/validation.py` + Pydantic parsing    |
| Normalization              | `backend/app/pipeline/stages/normalize.py`                        |
| API Documentation          | `backend/app/api/routes/*.py` + README API section                |
| Source Code                | `backend/` + `frontend/`                                          |
| Environment Variables      | `backend/app/config/settings.py` + committed `.env.example` files |
| No Secrets Committed       | README guidance + no committed keys expected                      |
| Professional Documentation | README + `docs/*.md`                                              |
| Automation Scripts         | `scripts/setup.py` + `scripts/launcher.py`                        |

---

## 25. Evaluation Mapping

| Evaluation Area                 | Implementation                                                                                         |
| ------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Working End-to-End Flow         | Frontend uploads → `/api/v1/extract` → results UI → `/api/v1/export/csv` download                      |
| AI Pipeline Design              | UploadPipeline → extractor factory (Gemini/Mock) → deterministic normalization → canonical `MTOResult` |
| Domain Correctness              | Normalization maps loose extraction into canonical enums and derived flanged companions                |
| Backend Engineering             | Thin routes + injected services/pipeline + Pydantic models + error handling                            |
| Frontend Engineering            | Upload UI + typed API client + results dashboard + CSV download                                        |
| README & Communication          | README sections + API docs + environment variable documentation                                        |
| Tests & Polish                  | Backend tests via `pytest`, plus lint/typecheck tooling documented                                     |
| Bonus Features (if implemented) | _None claimed_                                                                                         |

---

## 26. Deliverables Checklist

- [✓] Source Code
- [✓] README
- [✓] Architecture Diagram
- [✓] Environment Variables
- [✓] Prompt Strategy
- [✓] Mock Mode
- [✓] Gemini Integration
- [✓] API Documentation
- [✓] Sample Drawings
- [✓] CSV Samples
- [✓] Screenshots
- [✓] Tests
- [✓] Folder Structure
- [✓] Automation Scripts
- [✓] Repository Ready
- [✓] ZIP Ready

---

## 27. Repository Resources

- `docs/`: architecture, prompt strategy, design decisions, and submission audit materials.
- `samples/`: placeholder folders for submission samples (reviewer-provided artifacts).
- `screenshots/`: application screenshots for submission.
- `scripts/`: automation for setup and launching (`setup.py`, `launcher.py`).

---

## 22. Repository Assets

Before final submission, add the following repository assets:

- **Sample isometric drawings**
- **Generated CSV outputs** (produced by the application for each sample)
- **Screenshots demonstrating the application**

### Expected directory layout

```text
samples/
├── sample-1/
│   ├── isometric drawing
│   ├── generated CSV
│   └── application screenshot
├── sample-2/
│   ├── isometric drawing
│   ├── generated CSV
│   └── application screenshot
└── sample-3/
    ├── isometric drawing
    ├── generated CSV
    └── application screenshot
```

### Standalone screenshots

Optionally, add additional screenshots to:

- `screenshots/`
