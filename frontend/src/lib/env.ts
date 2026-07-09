/**
 * Typed access to public environment variables.
 *
 * Only `NEXT_PUBLIC_*` variables are available in the browser. Centralising
 * access here means the rest of the app never touches `process.env` directly,
 * giving us one place to document, default, and (later) validate configuration.
 */
export const env = {
  /** Base URL of the backend API. */
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000",
} as const;
