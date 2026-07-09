"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import { extractMto, getHealth } from "@/services/mtoService";
import type { ExtractResponse, HealthResponse, MTOResult } from "@/types/api";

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

  const [uploadedAt, setUploadedAt] = useState<string | null>(null);
  const [processingMs, setProcessingMs] = useState<number>(0);
  const [aiProvider, setAiProvider] = useState<"gemini" | "mock">("gemini");

  // Ref to store the progress interval
  const progressIntervalRef = useRef<NodeJS.Timeout | null>(null);

  // Clean up interval on unmount
  useEffect(() => {
    return () => {
      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }
    };
  }, []);

  // Simulate progress steps when in uploading or processing state
  const startProgressSimulation = useCallback(() => {
    // Clear any existing interval
    if (progressIntervalRef.current) {
      clearInterval(progressIntervalRef.current);
    }

    let currentProgress = 0;
    const increment = () => {
      // Define stages: uploading (0-30%), preparing (30-50%), analyzing (50-80%), generating (80-95%)
      // When we get a response, we'll jump to 100%
      if (currentProgress < 95) {
        // Slow down the progress as we approach 95%
        const incrementAmount = Math.random() * 2 + 0.5; // 0.5-2.5%
        currentProgress = Math.min(95, currentProgress + incrementAmount);
        setProgress(Math.round(currentProgress));
      }
    };

    progressIntervalRef.current = setInterval(increment, 100);
  }, []);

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

      // Start simulating progress
      startProgressSimulation();

      try {
        // Update status to processing (simulate upload complete)
        setStatus("processing");
        // Note: The actual upload progress is not tracked with fetch, so we simulate
        // the entire process. In a real app with progress tracking, we'd update
        // progress during the upload phase.

        const response = await extractMto(file);
        // Stop simulation and set to 100%
        stopProgressSimulation();
        setProgress(100);

        if (response.result) {
          setResult(response.result);
          setWarnings(response.warnings);

          setUploadedAt(response.file?.uploaded_at ?? null);
          setProcessingMs(response.file?.processing_ms ?? 0);

          // Backend returns the processing mode; we mirror it into the existing UI prop.
          setAiProvider(response.mode === "mock" ? "mock" : "gemini");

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
        setStatus("error");
      }
    },
    [startProgressSimulation, stopProgressSimulation],
  );

  const reset = useCallback(() => {
    stopProgressSimulation();
    setStatus("idle");
    setProgress(0);
    setResult(null);
    setError(null);
    setWarnings([]);
    setFileName("");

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
    uploadFile: handleUpload,
    reset,
    uploadedAt,
    processingMs,
    aiProvider,
  };
}
