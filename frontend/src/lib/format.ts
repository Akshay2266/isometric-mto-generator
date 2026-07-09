/**
 * Pure formatting helpers for display.
 *
 * Kept framework-agnostic and side-effect free so they are trivially testable
 * and reusable across components. Nothing here touches React or the DOM.
 */

/** Format a byte count as a human-readable size (e.g. "1.4 MB"). */
export function formatBytes(bytes: number): string {
  if (bytes <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const exponent = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  const value = bytes / 1024 ** exponent;
  const rounded = exponent === 0 ? value : Math.round(value * 10) / 10;
  return `${rounded} ${units[exponent]}`;
}

/** Format milliseconds as seconds with two decimals (e.g. "1.42 s"). */
export function formatDuration(ms: number): string {
  return `${(ms / 1000).toFixed(2)} s`;
}

/** Format a confidence fraction (0–1) as a whole-number percentage. */
export function formatConfidence(confidence: number): string {
  const clamped = Math.min(Math.max(confidence, 0), 1);
  return `${Math.round(clamped * 100)}%`;
}

/** Format a length in metres, or an em dash when absent. */
export function formatLength(lengthM: number | null): string {
  if (lengthM === null) return "—";
  return `${lengthM} m`;
}

/** Format a numeric quantity, trimming a trailing ".0" for whole numbers. */
export function formatQuantity(quantity: number): string {
  return Number.isInteger(quantity) ? String(quantity) : String(quantity);
}

/** Render an optional string, falling back to an em dash when empty. */
export function orDash(value: string | null | undefined): string {
  return value && value.trim() ? value : "—";
}

/** Format an ISO timestamp for display, tolerating parse failures. */
export function formatTimestamp(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
