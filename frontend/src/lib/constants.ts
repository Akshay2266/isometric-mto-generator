/**
 * Application-wide constants for the frontend.
 *
 * File-validation values mirror the backend's limits so the client can reject
 * bad files early (better UX).
 */

/** Accepted file extensions */
export const ACCEPTED_FILE_TYPES = [".png", ".jpg", ".jpeg", ".pdf"] as const;

/** Human-readable list of accepted formats for UI copy. */
export const ACCEPTED_FORMATS_LABEL = "PNG, JPG, or PDF";

/** The `accept` attribute value for the file input. */
export const FILE_INPUT_ACCEPT = ".png,.jpg,.jpeg,.pdf";

/** Maximum upload size in bytes (matches backend's 20 MB limit). */
export const MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024;

/** API endpoints relative to the origin. */
export const API_ENDPOINTS = {
  EXTRACT: "/api/v1/extract",
  EXPORT_CSV: "/api/v1/export/csv",
  HEALTH: "/api/v1/health",
} as const;