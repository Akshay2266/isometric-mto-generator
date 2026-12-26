/**
 * The single HTTP layer.
 *
 * Every network call in the app goes through here — it is the one place that
 * knows the base URL, applies a timeout, and normalises *all* failure modes
 * (network down, timeout, backend `ErrorResponse`, unexpected status) into a
 * single typed {@link ApiError}. Components and hooks never call `fetch`
 * directly, so error handling and messaging stay consistent and testable.
 */

import { env } from "@/lib/env";
import type { ErrorResponse } from "@/types/api";

/**
 * Default per-request timeout. Gemini extraction can be slow, and a free-tier
 * Render backend spins down after inactivity (cold start ~1 minute), so this
 * leaves room for both the wake-up and the AI call.
 */
const DEFAULT_TIMEOUT_MS = 150_000;

/**
 * A normalised, user-safe API error. `message` is always safe to display;
 * `code` lets callers branch (e.g. distinguish validation from server errors).
 */
export class ApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(message: string, code: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
  }
}

interface RequestOptions {
  method?: "GET" | "POST";
  body?: BodyInit;
  headers?: Record<string, string>;
  signal?: AbortSignal;
  timeoutMs?: number;
}

function buildUrl(path: string): string {
  const base = env.apiBaseUrl.replace(/\/$/, "");
  return `${base}${path}`;
}

/** Combine an optional caller signal with an internal timeout signal. */
function withTimeout(
  signal: AbortSignal | undefined,
  timeoutMs: number,
): { signal: AbortSignal; cancel: () => void } {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(new DOMException("timeout", "TimeoutError")), timeoutMs);
  if (signal) {
    if (signal.aborted) controller.abort();
    else signal.addEventListener("abort", () => controller.abort(), { once: true });
  }
  return { signal: controller.signal, cancel: () => clearTimeout(timer) };
}

/** Perform a request, returning the raw `Response` and translating transport errors. */
async function rawRequest(path: string, options: RequestOptions): Promise<Response> {
  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  const { signal, cancel } = withTimeout(options.signal, timeoutMs);
  try {
    return await fetch(buildUrl(path), {
      method: options.method ?? "GET",
      body: options.body,
      headers: options.headers,
      signal,
    });
  } catch (error) {
    // Distinguish an intentional timeout/abort from a genuine network failure.
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new ApiError("The request timed out. Please try again.", "timeout", 0);
    }
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("The request was cancelled.", "aborted", 0);
    }
    throw new ApiError(
      "Could not reach the server. If the service was idle, it may take up to a minute to start — please try again.",
      "network_error",
      0,
    );
  } finally {
    cancel();
  }
}

/** Read a non-2xx response body and raise a typed, user-safe ApiError. */
async function raiseForStatus(response: Response): Promise<never> {
  let message = "The server returned an unexpected error.";
  let code = "server_error";
  try {
    const body = (await response.json()) as Partial<ErrorResponse>;
    if (typeof body.message === "string" && body.message) message = body.message;
    if (typeof body.code === "string" && body.code) code = body.code;
  } catch {
    // Body was not JSON (or empty); keep the safe defaults above.
  }
  throw new ApiError(message, code, response.status);
}

/** POST multipart/form-data and parse a typed JSON response. */
export async function postForm<T>(
  path: string,
  formData: FormData,
  options: Pick<RequestOptions, "signal" | "timeoutMs"> = {},
): Promise<T> {
  const response = await rawRequest(path, { method: "POST", body: formData, ...options });
  if (!response.ok) await raiseForStatus(response);
  return (await response.json()) as T;
}

/** GET and parse a typed JSON response. */
export async function getJson<T>(
  path: string,
  options: Pick<RequestOptions, "signal" | "timeoutMs"> = {},
): Promise<T> {
  const response = await rawRequest(path, { method: "GET", ...options });
  if (!response.ok) await raiseForStatus(response);
  return (await response.json()) as T;
}

/** POST JSON and return the raw `Response` (for binary/file downloads). */
export async function postJsonForBlob(
  path: string,
  payload: unknown,
  options: Pick<RequestOptions, "signal" | "timeoutMs"> = {},
): Promise<Blob> {
  const response = await rawRequest(path, {
    method: "POST",
    body: JSON.stringify(payload),
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) await raiseForStatus(response);
  return await response.blob();
}
