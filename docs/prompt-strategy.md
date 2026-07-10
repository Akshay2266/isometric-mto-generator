# Prompt Strategy (Gemini)

This document explains how the application prompts Gemini and how the backend keeps the model output safe for downstream engineering logic.

> Note: Prompting is only one layer in the pipeline. Schema validation and deterministic normalization are the primary safety mechanisms.

---

## Objective

Extract a **Material Take-Off (MTO)** from a single piping isometric drawing image, returning:

1. `metadata` fields from the drawing title block (e.g., drawing number, revision, service)
2. `items` describing each distinct material component the model can observe (pipe runs, fittings, flanges, valves, etc.)

The result must be **structured JSON** matching the backend’s Pydantic schema.

---

## Prompt Design Philosophy

### 1) Structured-output first

The prompt instructs the model to emit **ONLY structured JSON**, with no commentary and no Markdown.

In parallel, the backend also enforces schema conformity using Gemini structured output mode (`response_schema=RawExtraction`) and Pydantic validation.

### 2) Deterministic downstream rules

Even if the model is imperfect, downstream normalization converts the raw output into a canonical domain model (`MTOResult`) using mapping + defaults + business rules.

This “don’t trust the AI” layer is implemented in `backend/app/pipeline/stages/normalize.py`.

### 3) Uncertainty is expected

The prompt explicitly instructs the model to:

- include a per-row `confidence`
- omit values when fields are not legible
- avoid fabricating materials not present in the drawing

---

## Vision Prompting Strategy

The backend sends:

- the normalized drawing image (PNG bytes)
- the `USER_INSTRUCTION`
- a `SYSTEM_INSTRUCTION` describing the engineering extraction task

The instructions define:

- the component categories the model should use
- how to represent engineering fields (pipe size, schedule/rating, material, end type)
- output rules (JSON-only)

Prompt artifacts live in:

- `backend/prompts/mto_extraction.py`

---

## Structured JSON Output

The backend uses structured-output mode so Gemini returns schema-conformant JSON.

### JSON schema usage

In `backend/app/services/extractors/gemini.py`, Gemini is called with:

- `response_mime_type="application/json"`
- `response_schema=RawExtraction`

Then the backend:

- parses the response text via `json.loads`
- validates the result via `RawExtraction.model_validate(...)`

---

## Schema Validation

Schema validation occurs in two places:

1. **Provider-level structured output**
   - Gemini is requested to generate data conforming to `RawExtraction`.

2. **Backend-level Pydantic validation**
   - Any malformed JSON or schema mismatch is treated as provider failure.
   - Provider failures raise a domain `ExtractionError`.

This failure is intentionally handled by `ResilientExtractor` which can fall back to mock mode.

---

## Hallucination Prevention

This project prevents hallucinated materials primarily by:

1. **Output constraints**
   - JSON-only output
   - schema enforcement

2. **Normalization fallback behavior**
   - normalization maps unknown values to canonical enums (e.g., `Unknown`)
   - derived rows (gaskets + bolt sets) are created only for explicit flanged joints

3. **Confidence & uncertainty propagation**
   - model output includes a per-item `confidence`.
   - domain validators clamp/validate confidence.

Additionally, the prompt instructs the model not to fabricate unseen components when the drawing is unclear.

---

## Ambiguity Handling

The prompt’s ambiguity strategy is explicit:

- omit values that are not legible
- lower confidence when uncertain
- do not fabricate components that are not observable

Normalization then applies safe mapping:

- unknown categories → `MaterialCategory.UNKNOWN`
- missing unit values are defaulted by category rules (pipe vs discrete items)

---

## Confidence Strategy

### What the model provides

Each raw item includes `confidence` in the range `[0.0, 1.0]`.

### How the backend uses it

- the `MTOItem` model enforces/validates confidence
- normalization passes confidence through while clamping/validating via domain validators
- the frontend computes and displays summary confidence values

---

## Mock Mode Strategy

Mock mode exists to guarantee an end-to-end demonstration even when Gemini cannot be used.

The backend selects extraction mode using configuration:

- Mock mode is active when `GEMINI_API_KEY` is absent or `FORCE_MOCK` is enabled.

Additionally, Gemini runtime failures (timeouts, malformed output, validation errors) are handled by `ResilientExtractor` which falls back to `MockExtractor` and records warnings.

---

## Prompt Evolution

The prompt is versioned.

- `PROMPT_VERSION` is defined in `backend/prompts/mto_extraction.py`

This enables repeatable extraction behavior and traceability when prompt wording changes.

---

## Future Prompt Improvements

The repository documents future improvements at the prompting level; they are explicitly ideas and not implemented unless otherwise stated.

Potential prompt enhancements that are mentioned as future work:

- Few-shot prompting
- Tool calling
- Confidence scoring refinements
- Bounding-box detection
- Fine-tuned vision models
- Multi-image reasoning

</details>
