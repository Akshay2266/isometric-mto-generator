"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import { extractMto, getHealth } from "@/services/mtoService";
import type { ExtractResponse, MTOResult } from "@/types/api";

export type ProcessingLogState = "active" | "done" | "error";

export interface ProcessingLogEntry {
  key: string;
  label: string;
  state: ProcessingLogState;
}

/** Stages shown in the live processing log, in order, keyed by progress % reached. */
const PROCESSING_STAGES: readonly { at: number; key: string; label: string }[] = [
  { at: 0, key: "upload", label: "Uploading drawing to server" },
  { at: 20, key: "prepare", label: "Validating and preparing the drawing image" },
  { at: 40, key: "analyze", label: "Sending drawing to the AI vision model" },
  { at: 62, key: "extract", label: "Extracting material take-off line items" },
  { at: 82, key: "normalize", label: "Normalizing quantities, end types and materials" },
];

/** Minimum time (ms) the processing log stays visible so it is never a flash. */
const MIN_PROCESSING_MS = 1800;

const delay = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

/**
 * Hook to handle the MTO generation process: upload, processing, and results.
 */
export function useMtoGeneration() {
  const [status, setStatus] = useState<"idle" | "uploading" | "processing" | "success" | "error">(
    "idle",
  );
  const [progress, setProgress] = useState(0);
  const [result, setResult] = useState<MTOResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [mockMode, setMockMode] = useState<boolean>(false);
  const [fileName, setFileName] = useState<string>("");
  const [logs, setLogs] = useState<ProcessingLogEntry[]>([]);

  const [uploadedAt, setUploadedAt] = useState<string | null>(null);
  const [processingMs, setProcessingMs] = useState<number>(0);
  const [aiProvider, setAiProvider] = useState<"gemini" | "mock">("gemini");

  // Ref to store the progress interval
  const progressIntervalRef = useRef<NodeJS.Timeout | null>(null);
  // Index of the stage currently shown as "active" in the processing log.
  const stageIndexRef = useRef(0);

  // Clean up interval on unmount
  useEffect(() => {
    return () => {
      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }
    };
  }, []);

  /** Mark stages up to `index - 1` as done and `index` as active. */
  const activateStage = useCallback((index: number) => {
    const clamped = Math.max(0, Math.min(index, PROCESSING_STAGES.length - 1));
    stageIndexRef.current = clamped;
    setLogs(
      PROCESSING_STAGES.slice(0, clamped + 1).map((stage, i) => ({
        key: stage.key,
        label: stage.label,
        state: i < clamped ? "done" : "active",
      })),
    );
  }, []);

  // Simulate progress steps when in uploading or processing state
  const startProgressSimulation = useCallback(() => {
    if (progressIntervalRef.current) {
      clearInterval(progressIntervalRef.current);
    }

    stageIndexRef.current = 0;
    activateStage(0);
    setProgress(0);

    let currentProgress = 0;
    const increment = () => {
      // Define stages: uploading (0-30%), preparing (30-50%), analyzing (50-80%), generating (80-95%)
      // When we get a response, we'll jump to 100%
      if (currentProgress < 95) {
        // Slow down the progress as we approach 95%
        const incrementAmount = Math.random() * 2 + 0.5; // 0.5-2.5%
        currentProgress = Math.min(95, currentProgress + incrementAmount);
        setProgress(Math.round(currentProgress));

        // Advance the processing log as progress crosses stage thresholds.
        let nextIndex = stageIndexRef.current;
        while (
          nextIndex + 1 < PROCESSING_STAGES.length &&
          currentProgress >= PROCESSING_STAGES[nextIndex + 1].at
        ) {
          nextIndex += 1;
        }
        if (nextIndex !== stageIndexRef.current) activateStage(nextIndex);
      }
    };

    progressIntervalRef.current = setInterval(increment, 100);
  }, [activateStage]);

  const stopProgressSimulation = useCallback(() => {
    if (progressIntervalRef.current) {
      clearInterval(progressIntervalRef.current);
      progressIntervalRef.current = null;
    }
  }, []);

  // Check health to determine if we're in mock mode
  useEffect(() => {
    let isMounted = true;
    const checkHealth = async () => {
      try {
        const health = await getHealth();
        if (isMounted) {
          setMockMode(health.mock_mode);
        }
      } catch (err) {
        // If health check fails, assume mock mode for resilience
        if (isMounted) {
          setMockMode(true);
        }
      }
    };

    checkHealth();
    return () => {
      isMounted = false;
    };
  }, []);

  const handleUpload = useCallback(
    async (file: File) => {
      // Reset state
      setStatus("uploading");
      setProgress(0);
      setError(null);
      setResult(null);
      setWarnings([]);
      setFileName(file.name);

      // Start simulating progress + processing log
      startProgressSimulation();
      const startedAt = Date.now();

      try {
        // Update status to processing (simulate upload complete)
        setStatus("processing");
        // Note: The actual upload progress is not tracked with fetch, so we simulate
        // the entire process.

        const response = await extractMto(file);

        // Keep the log visible for a minimum window even if the backend answers instantly.
        const elapsed = Date.now() - startedAt;
        if (elapsed < MIN_PROCESSING_MS) await delay(MIN_PROCESSING_MS - elapsed);

        // Stop simulation and set to 100%
        stopProgressSimulation();
        activateStage(PROCESSING_STAGES.length - 1);
        setProgress(100);

        if (response.result) {
          const itemCount = response.result.items.length;
          setResult(response.result);
          setWarnings(response.warnings);

          setUploadedAt(response.file?.uploaded_at ?? null);
          setProcessingMs(response.file?.processing_ms ?? 0);

          // Backend returns the processing mode; we mirror it into the existing UI prop.
          setAiProvider(response.mode === "mock" ? "mock" : "gemini");

          setLogs((prev) => [
            ...prev.map((entry) => ({ ...entry, state: "done" as const })),
            {
              key: "complete",
              label: `Material take-off ready (${itemCount} items)`,
              state: "done",
            },
          ]);

          setStatus("success");
          // Keep progress at 100% for a moment then reset after delay
          setTimeout(() => {
            setProgress(0);
          }, 1500);
        } else {
          // This shouldn't happen with current backend, but handle anyway
          throw new Error("No result returned from processing");
        }
      } catch (err) {
        stopProgressSimulation();
        setProgress(0);
        setError(
          err instanceof Error ? err.message : "An unknown error occurred during processing",
        );
        setLogs((prev) => [
          ...prev.map((entry) => ({
            ...entry,
            state: entry.state === "active" ? ("error" as const) : entry.state,
          })),
          {
            key: "failed",
            label: "Processing failed — see the error message below",
            state: "error",
          },
        ]);
        setStatus("error");
      }
    },
    [activateStage, startProgressSimulation, stopProgressSimulation],
  );

  const reset = useCallback(() => {
    stopProgressSimulation();
    setStatus("idle");
    setProgress(0);
    setResult(null);
    setError(null);
    setWarnings([]);
    setFileName("");
    setLogs([]);
    stageIndexRef.current = 0;

    setUploadedAt(null);
    setProcessingMs(0);
    setAiProvider("gemini");
  }, [stopProgressSimulation]);

  return {
    status,
    progress,
    result,
    error,
    warnings,
    mockMode,
    fileName,
    logs,
    uploadFile: handleUpload,
    reset,
    uploadedAt,
    processingMs,
    aiProvider,
  };
}
