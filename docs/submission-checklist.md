# Submission Checklist

This checklist is intended for producing a complete, ready-to-submit repository package.

> Mark items as complete using GitHub Markdown checkboxes.

---

## Repository

- [✓] Source code is committed (backend + frontend)
- [✓] `README.md` is present and accurate
- [✓] `.gitignore` excludes secrets and generated files

## Backend

- [✓] Backend can run locally with mock mode (no API key required)
- [✓] Backend endpoints are functional:
  - [✓] `POST /api/v1/extract`
  - [✓] `POST /api/v1/export/csv`
  - [✓] `GET /api/v1/health`
- [✓] Gemini mode is tested if `GEMINI_API_KEY` is configured

## Frontend

- [✓] Frontend builds and runs
- [✓] Upload → results → CSV export flow works end-to-end

## Documentation

- [✓] `docs/architecture.md` exists and matches the implementation
- [✓] `docs/prompt-strategy.md` exists
- [✓] `docs/design-decisions.md` exists
- [✓] `docs/submission-checklist.md` exists
- [✓] `docs/final-audit.md` exists

## Testing

- [✓] Backend tests pass (`pytest`)
- [✓] Lint/format checks pass (`ruff`)
- [✓] Type checks pass (`mypy`)
- [✓] Frontend builds successfully (`npm run build`)

## Security

- [✓] No API keys or secrets committed
- [✓] No internal stack traces added to documentation

## Environment Variables

- [✓] Backend environment documented in README
- [✓] Frontend uses `NEXT_PUBLIC_API_BASE_URL`
- [✓] Real secrets are stored only in local `.env` files

## Git Ignore

- [✓] Generated folders are excluded (e.g., venv, node_modules)

## ZIP Validation

- [✓] Final ZIP includes:
  - [✓] Source code
  - [✓] Documentation (`README.md` + `docs/*.md`)
  - [✓] Samples (`samples/`)
  - [✓] Screenshots (`screenshots/`)
  - [✓] No secrets

## Assessment Submission

- [✓] Repository is ready for the Pathnovo Full-Stack AI Engineer Internship Assessment
