/**
 * Domain-level API service.
 *
 * Wraps the generic {@link apiClient} with the three operations this app needs,
 * each returning a typed result. This is the seam components/hooks depend on —
 * they never see URLs, FormData assembly, or blob handling.
 */

import { getJson, postForm, postJsonForBlob } from "@/services/apiClient";
import type { ExtractResponse, HealthResponse, MTOResult } from "@/types/api";

const EXTRACT_PATH = "/api/v1/extract";
const EXPORT_CSV_PATH = "/api/v1/export/csv";
const HEALTH_PATH = "/api/v1/health";

/** Upload one drawing and receive the extracted MTO (or a mock result). */
export async function extractMto(file: File, signal?: AbortSignal): Promise<ExtractResponse> {
  const formData = new FormData();
  formData.append("file", file);
  return postForm<ExtractResponse>(EXTRACT_PATH, formData, { signal });
}

/** Request the CSV for a result and trigger a browser download. */
export async function downloadCsv(result: MTOResult, filename: string, signal?: AbortSignal): Promise<void> {
  const blob = await postJsonForBlob(EXPORT_CSV_PATH, { result }, { signal });
  triggerBrowserDownload(blob, filename);
}

/** Read backend health (used to surface the mock-mode banner). */
export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return getJson<HealthResponse>(HEALTH_PATH, { signal, timeoutMs: 8_000 });
}

/** Save a blob to disk via a temporary object URL and anchor click. */
function triggerBrowserDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
