/**
 * TypeScript mirror of the backend API contract.
 *
 * These types are hand-maintained from the FastAPI/Pydantic models (verified
 * against the live OpenAPI schema). They are the single source of truth for
 * API shapes on the frontend — no other file redefines them. Keeping them in
 * one module makes drift obvious and keeps every consumer strongly typed.
 */

// --- Enums (string unions mirror the backend StrEnums) ----------------------

export type MaterialCategory =
  | "Pipe"
  | "Fitting"
  | "Flange"
  | "Valve"
  | "Gasket"
  | "Bolt"
  | "Support"
  | "Instrument"
  | "Unknown";

export type EndType = "BW" | "SW" | "THD" | "FLGD" | "PE" | "Unknown";

export type Unit = "EA" | "M" | "SET" | "NO";

export type ProcessingStatus = "pending" | "processing" | "completed" | "failed";

export type ResponseMode = "gemini" | "mock";

// --- Domain models ----------------------------------------------------------

export interface BoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface MTOItem {
  item_number: number;
  category: MaterialCategory;
  description: string;
  pipe_size: string | null;
  schedule: string | null;
  material: string | null;
  end_type: EndType | null;
  quantity: number;
  unit: Unit;
  length_m: number | null;
  confidence: number;
  remarks: string | null;
  page: number | null;
  bounding_box: BoundingBox | null;
}

export interface DrawingMetadata {
  drawing_number: string | null;
  line_number: string | null;
  revision: string | null;
  sheet: string | null;
  project: string | null;
  service: string | null;
}

export interface Summary {
  total_items: number;
  total_pipe_length_m: number;
  /** Counts per category, keyed by category value (partial — absent = 0). */
  category_counts: Partial<Record<MaterialCategory, number>>;
  average_confidence: number;
}

export interface MTOResult {
  metadata: DrawingMetadata;
  items: MTOItem[];
  summary: Summary;
}

export interface FileMetadata {
  original_filename: string;
  content_type: string;
  size_bytes: number;
  image_width: number;
  image_height: number;
  page_count: number;
  uploaded_at: string;
  processing_ms: number;
}

// --- Response envelopes ------------------------------------------------------

export interface ExtractResponse {
  status: ProcessingStatus;
  mode: ResponseMode;
  file: FileMetadata;
  result: MTOResult | null;
  warnings: string[];
}

export interface HealthResponse {
  status: string;
  environment: string;
  mock_mode: boolean;
  version: string;
}

/** The single error envelope the backend returns for handled failures. */
export interface ErrorResponse {
  code: string;
  message: string;
  detail?: string | null;
}

/** Request body for the stateless CSV export endpoint. */
export interface CsvExportRequest {
  result: MTOResult;
}
