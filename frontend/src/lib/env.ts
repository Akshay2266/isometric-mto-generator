/**
 * Typed access to public environment variables.
 *
 * Only `NEXT_PUBLIC_*` variables are available in the browser. Centralising
 * access here means the rest of the app never touches `process.env` directly,
 * giving us one place to document, default, and (later) validate configuration.
 */
/**
 * Normalise an API base URL value.
 *
 * Render Blueprints can inject a service's bare hostname (no scheme) via
 * `fromService`, so a value without `http(s)://` is assumed to be an HTTPS
 * host. Empty/whitespace values fall back to the local development default.
 */
function resolveApiBaseUrl(raw: string | undefined): string {
  const value = raw?.trim();
  if (!value) return "http://127.0.0.1:8000";
  if (/^https?:\/\//i.test(value)) return value;
  return `https://${value}`;
}

export const env = {
  /** Base URL of the backend API. */
  apiBaseUrl: resolveApiBaseUrl(process.env.NEXT_PUBLIC_API_BASE_URL),
} as const;
