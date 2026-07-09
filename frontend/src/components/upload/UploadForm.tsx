import React from "react";
import type { ChangeEvent, FormEvent, ReactNode } from "react";
import { Button } from "@/components/ui/Button";
import { Dropzone } from "@/components/ui/Dropzone";
import { cn } from "@/lib/cn";
import { Spinner } from "@/components/ui/Spinner";

interface UploadFormProps {
  /** Called when upload process starts */
  onUploadStart: (file: File) => Promise<void>;
  /** Called when upload completes successfully */
  onUploadSuccess: (fileName: string) => void;
  /** Called when upload fails */
  onUploadError: (error: string) => void;
  /** Current upload status */
  status: "idle" | "uploading" | "processing" | "success" | "error";
  /** Progress percentage (0-100) */
  progress?: number;
  /** Optional custom error message */
  error?: string;
  /** Children to render inside the form (overrides default UI) */
  children?: ReactNode;
}

/**
 * Form for uploading and processing a file with progress tracking.
 */
export function UploadForm({
  onUploadStart,
  onUploadSuccess,
  onUploadError,
  status,
  progress,
  error,
  children,
}: UploadFormProps) {
  const [file, setFile] = React.useState<File | null>(null);
  const [isProcessing, setIsProcessing] = React.useState(false);

  const handleFileChange = (file: File) => {
    setFile(file);
  };

  const handleRemoveFile = () => {
    setFile(null);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setIsProcessing(true);
    try {
      await onUploadStart(file);
      onUploadSuccess(file.name);
    } catch (err) {
      setIsProcessing(false);
      onUploadError(err instanceof Error ? err.message : "An unknown error occurred");
    }
  };

  // Status-based messaging
  const getStatusMessage = () => {
    switch (status) {
      case "idle":
        return file ? "Ready to upload" : "Drag & drop a file here, or click to select";
      case "uploading":
        return "Uploading...";
      case "processing":
        return "Processing drawing...";
      case "success":
        return "Upload successful!";
      case "error":
        return error || "Upload failed";
      default:
        return "";
    }
  };

  const getStatusVariant = () => {
    switch (status) {
      case "success":
        return "success";
      case "error":
        return "destructive";
      default:
        return "default";
    }
  };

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
            isDisabled={status === "uploading" || status === "processing"}
          />
          {status !== "idle" && (
            <div className="space-y-2">
              {status === "processing" && progress !== undefined && (
                <div className="h-2.5 w-full rounded-full bg-slate-200">
                  <div
                    className="h-2.5 rounded-full bg-blue-600 transition-all"
                    style={{ width: `${progress}%` }}
                  ></div>
                </div>
              )}
              <p className="text-center text-sm">{getStatusMessage()}</p>
            </div>
          )}
          <div className="flex justify-center space-x-3">
            {status === "idle" && file && (
              <Button variant="primary" onClick={handleSubmit} disabled={isProcessing}>
                Upload & Process
              </Button>
            )}
            {status === "idle" && !file && (
              <Button variant="ghost" disabled>
                Upload & Process
              </Button>
            )}
            {(status === "uploading" || status === "processing") && (
              <Button variant="secondary" disabled>
                {status === "uploading" ? "Uploading..." : "Processing..."}
                <Spinner className="inline-block h-4 w-4" />
              </Button>
            )}
            {(status === "success" || status === "error") && (
              <Button variant="ghost" onClick={() => setFile(null)}>
                Upload Another
              </Button>
            )}
          </div>
        </>
      )}
    </form>
  );
}
