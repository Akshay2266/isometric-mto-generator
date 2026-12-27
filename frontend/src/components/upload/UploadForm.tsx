import React from "react";
import type { FormEvent, ReactNode } from "react";
import { Button } from "@/components/ui/Button";
import { Dropzone } from "@/components/ui/Dropzone";
import { cn } from "@/lib/cn";
import { Spinner } from "@/components/ui/Spinner";
import type { ProcessingLogEntry } from "@/hooks/useMtoGeneration";

interface UploadFormProps {
  /** Called when upload process starts */
  onUploadStart: (file: File) => Promise<void>;
  /** Called when upload completes successfully */
  onUploadSuccess: (fileName: string) => void;
  /** Called when upload fails */
  onUploadError: (error: string) => void;
  /** Clear the hook state so a new drawing can be processed */
  onReset: () => void;
  /** Current upload status */
  status: "idle" | "uploading" | "processing" | "success" | "error";
  /** Progress percentage (0-100) */
  progress?: number;
  /** Optional custom error message */
  error?: string;
  /** Live processing log entries */
  logs?: ProcessingLogEntry[];
  /** Children to render inside the form (overrides default UI) */
  children?: ReactNode;
}

const STATUS_LABELS: Record<ProcessingLogEntry["state"], string> = {
  active: "In progress…",
  done: "Done",
  error: "Failed",
};

/**
 * Form for uploading and processing a file with progress tracking.
 */
export function UploadForm({
  onUploadStart,
  onUploadSuccess,
  onUploadError,
  onReset,
  status,
  progress,
  error,
  logs = [],
  children,
}: UploadFormProps) {
  const [file, setFile] = React.useState<File | null>(null);
  const [isProcessing, setIsProcessing] = React.useState(false);
  const [localError, setLocalError] = React.useState<string | null>(null);

  const isBusy = status === "uploading" || status === "processing";

  const handleFileChange = (file: File) => {
    setLocalError(null);
    setFile(file);
    // Picking a new drawing after a previous run clears the old result so the
    // form returns to a ready-to-process state.
    if (status === "success" || status === "error") {
      onReset();
    }
  };

  const handleRemoveFile = () => {
    setLocalError(null);
    setFile(null);
  };

  const handleUploadAnother = () => {
    setLocalError(null);
    setFile(null);
    setIsProcessing(false);
    onReset();
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file || isBusy || isProcessing) return;

    setLocalError(null);
    setIsProcessing(true);
    try {
      await onUploadStart(file);
      onUploadSuccess(file.name);
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : "An unknown error occurred");
      onUploadError(err instanceof Error ? err.message : "An unknown error occurred");
    } finally {
      setIsProcessing(false);
    }
  };

  // Status-based messaging
  const getStatusMessage = () => {
    switch (status) {
      case "idle":
        return file ? "Ready to upload" : "";
      case "uploading":
        return "Uploading drawing…";
      case "processing":
        return "Processing drawing…";
      case "success":
        return "Upload successful!";
      case "error":
        return error || "Upload failed";
      default:
        return "";
    }
  };

  const canSubmit = !!file && !isBusy && !isProcessing;
  const showLogs = isBusy || status === "success" || status === "error";

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {children ? (
        <div>{children}</div>
      ) : (
        <>
          <Dropzone
            onFileChange={handleFileChange}
            onFileRemove={handleRemoveFile}
            file={file}
            isDisabled={isBusy}
            error={localError ?? undefined}
          />

          {/* Progress + live processing log */}
          {showLogs && (
            <div className="space-y-3 rounded-lg border border-slate-200 bg-white p-4">
              {isBusy && progress !== undefined && (
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs font-medium text-slate-600">
                    <span>Processing progress</span>
                    <span>{progress}%</span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
                    <div
                      className="h-2.5 rounded-full bg-blue-600 transition-all duration-200"
                      style={{ width: `${progress}%` }}
                    />
                  </div>
                </div>
              )}

              {logs.length > 0 && (
                <ol className="space-y-1.5" aria-live="polite" aria-label="Processing log">
                  {logs.map((entry) => (
                    <li key={entry.key} className="flex items-start gap-2.5 text-sm">
                      <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center">
                        {entry.state === "active" && <Spinner size="sm" />}
                        {entry.state === "done" && (
                          <svg
                            viewBox="0 0 20 20"
                            fill="currentColor"
                            className="h-4 w-4 text-green-600"
                            aria-hidden="true"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.704 5.29a1 1 0 0 1 .006 1.414l-7.5 7.5a1 1 0 0 1-1.414 0l-3.5-3.5a1 1 0 1 1 1.414-1.414L8.5 12.086l6.79-6.79a1 1 0 0 1 1.414-.006z"
                              clipRule="evenodd"
                            />
                          </svg>
                        )}
                        {entry.state === "error" && (
                          <svg
                            viewBox="0 0 20 20"
                            fill="currentColor"
                            className="h-4 w-4 text-red-600"
                            aria-hidden="true"
                          >
                            <path
                              fillRule="evenodd"
                              d="M10 18a8 8 0 1 0 0-16 8 8 0 0 0 0 16zm-1-5a1 1 0 1 0 2 0 1 1 0 0 0-2 0zm.25-8a.75.75 0 0 0-.75.75v4a.75.75 0 0 0 1.5 0v-4a.75.75 0 0 0-.75-.75z"
                              clipRule="evenodd"
                            />
                          </svg>
                        )}
                      </span>
                      <span
                        className={cn(
                          "leading-snug",
                          entry.state === "active" && "font-medium text-slate-900",
                          entry.state === "done" && "text-slate-600",
                          entry.state === "error" && "font-medium text-red-700",
                        )}
                      >
                        {entry.label}
                        <span className="sr-only"> — {STATUS_LABELS[entry.state]}</span>
                      </span>
                    </li>
                  ))}
                </ol>
              )}

              {!isBusy && getStatusMessage() && (
                <p
                  className={cn(
                    "text-center text-sm font-medium",
                    status === "success" && "text-green-700",
                    status === "error" && "text-red-600",
                  )}
                >
                  {getStatusMessage()}
                </p>
              )}
            </div>
          )}

          {/* Action buttons */}
          <div className="flex flex-wrap justify-center gap-3">
            {canSubmit && (
              <Button type="submit" variant="primary">
                Upload &amp; Process
              </Button>
            )}
            {isBusy && (
              <Button type="button" variant="secondary" disabled>
                {status === "uploading" ? "Uploading..." : "Processing..."}
                <Spinner className="inline-block h-4 w-4" />
              </Button>
            )}
            {(status === "success" || status === "error") && !isBusy && (
              <Button type="button" variant="ghost" onClick={handleUploadAnother}>
                Upload Another
              </Button>
            )}
          </div>
        </>
      )}
    </form>
  );
}
