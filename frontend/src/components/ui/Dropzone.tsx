import React from "react";
import type { ChangeEvent, DragEvent, RefObject } from "react";
import { cn } from "@/lib/cn";
import { formatBytes } from "@/lib/format";
import { Spinner } from "./Spinner";

// ---- Constants --------------------------------------------------------------

const ALLOWED_EXTENSIONS = [".png", ".jpg", ".jpeg", ".pdf"] as const;
const MAX_FILE_SIZE = 20 * 1024 * 1024; // 20 MB

// ---- Component --------------------------------------------------------------

interface DropzoneProps {
  /** Called when a valid file is selected. */
  onFileChange: (file: File) => void;
  /** Called when the user removes the current file. */
  onFileRemove?: () => void;
  /** The file currently selected (if any). */
  file?: File | null;
  /** Whether the dropzone should be disabled. */
  isDisabled?: boolean;
  /** Optional custom error text to display. */
  error?: string;
}

/**
 * A file dropzone with drag-and-drop support, validation, and preview.
 * Mirrors the backend's validation rules so the client can reject bad files early.
 */
export function Dropzone({
  onFileChange,
  onFileRemove,
  file,
  isDisabled = false,
  error,
}: DropzoneProps) {
  const [isDragActive, setIsDragActive] = React.useState(false);
  const [validationError, setValidationError] = React.useState<string | null>(null);

  const inputRef = React.useRef<HTMLInputElement>(null);

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isDisabled) setIsDragActive(true);
  };

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragActive(false);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragActive(false);

    const dt = e.dataTransfer;
    if (!dt?.files?.length) return;

    const droppedFile = dt.files[0];
    validateAndSetFile(droppedFile);
  };

  const handleFileSelect = (e: ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0];
    if (selected) validateAndSetFile(selected);
    // Reset input value so the same file can be re-selected later
    if (inputRef.current) inputRef.current.value = "";
  };

  const validateAndSetFile = (candidate: File) => {
    setValidationError(null);

    const isValidExt = ALLOWED_EXTENSIONS.some((ext) => candidate.name.toLowerCase().endsWith(ext));
    if (!isValidExt) {
      setValidationError(`Unsupported file type. Allowed: ${ALLOWED_EXTENSIONS.join(", ")}`);
      return;
    }

    if (candidate.size > MAX_FILE_SIZE) {
      setValidationError(`File too large. Maximum size is ${formatBytes(MAX_FILE_SIZE)}.`);
      return;
    }

    onFileChange(candidate);
  };

  const handleRemove = () => {
    onFileRemove?.();
  };

  // --- Preview logic ---------------------------------------------------------

  const isImage = file?.type.startsWith("image/");
  const previewUrl = isImage && file ? URL.createObjectURL(file) : null;

  const fileIcon = file ? (
    file.type === "application/pdf" ? (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
        strokeWidth={1.5}
        stroke="currentColor"
        className="h-8 w-8 text-red-500"
        aria-hidden="true"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9z"
        />
      </svg>
    ) : (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
        strokeWidth={1.5}
        stroke="currentColor"
        className="h-8 w-8 text-slate-400"
        aria-hidden="true"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M2.25 15.75l5.159-5.159a2.25 2.25 0 0 1 3.182 0l5.159 5.159m-1.5-1.5l1.409-1.409a2.25 2.25 0 0 1 3.182 0l2.909 2.909m-18 3.75h16.5a1.5 1.5 0 0 0 1.5-1.5V6a1.5 1.5 0 0 0-1.5-1.5H3.75A1.5 1.5 0 0 0 2.25 6v12a1.5 1.5 0 0 0 1.5 1.5zm10.5-11.25h.008v.008h-.008V8.25zm.375 0a.375.375 0 1 1-.75 0 .375.375 0 0 1 .75 0z"
        />
      </svg>
    )
  ) : (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
      strokeWidth={1.5}
      stroke="currentColor"
      className="h-8 w-8 text-slate-400"
      aria-hidden="true"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5"
      />
    </svg>
  );

  // --- Render ----------------------------------------------------------------

  return (
    <section
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      className={cn(
        "rounded-lg border-2 border-dashed p-6 text-center",
        "transition-colors duration-150",
        isDragActive && "border-blue-500 bg-blue-50",
        !isDragActive && "border-slate-300 hover:border-slate-400",
        isDisabled && "cursor-not-allowed opacity-60",
      )}
    >
      <input
        ref={inputRef}
        type="file"
        accept={ALLOWED_EXTENSIONS.join(",")}
        disabled={isDisabled}
        onChange={handleFileSelect}
        className="hidden"
      />

      {/* Dropzone content */}
      <div className="flex w-full flex-col items-center gap-4">
        {/* Icon / Preview */}
        {!file ? (
          <div className="flex items-center justify-center">
            <div className="rounded-lg border border-slate-300 p-4">{fileIcon}</div>
          </div>
        ) : previewUrl ? (
          <img
            src={previewUrl}
            alt="File preview"
            className="max-h-48 max-w-xs rounded-lg border border-slate-200 object-contain"
          />
        ) : (
          <div className="flex items-center justify-center">
            <div className="rounded-lg border border-slate-300 p-4">{fileIcon}</div>
          </div>
        )}

        {/* File info / hint */}
        <div className="w-full text-center">
          {!file ? (
            <p className="text-sm text-slate-600">
              Drag & drop your drawing here, or{" "}
              <button
                type="button"
                onClick={() => inputRef.current?.click()}
                className="font-medium text-slate-900 underline underline-offset-2 hover:text-blue-700"
              >
                click to browse
              </button>
            </p>
          ) : (
            <>
              <p className="truncate font-medium text-slate-900">{file.name}</p>
              <p className="mt-0.5 text-xs text-slate-500">{formatBytes(file.size)}</p>
            </>
          )}

          <p className="mt-2 text-xs text-slate-400">
            Supported: {ALLOWED_EXTENSIONS.join(", ")} · Max: {formatBytes(MAX_FILE_SIZE)}
          </p>
        </div>

        {/* Actions when file is selected */}
        {file && !isDisabled && (
          <div className="flex w-full items-center justify-center gap-2">
            <button
              type="button"
              onClick={() => inputRef.current?.click()}
              className={cn(
                "rounded-md px-3 py-1.5 text-sm font-medium transition-colors",
                "bg-blue-600 text-white hover:bg-blue-700",
              )}
            >
              Change File
            </button>
            <button
              type="button"
              onClick={handleRemove}
              className={cn(
                "rounded-md px-3 py-1.5 text-sm font-medium transition-colors",
                "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50",
              )}
            >
              Remove
            </button>
          </div>
        )}

        {/* Error message */}
        {(error || validationError) && (
          <p className="w-full text-center text-sm text-red-600">{error || validationError}</p>
        )}

        {/* Upload indicator when disabled */}
        {isDisabled && !file && (
          <div className="flex items-center justify-center gap-2 text-sm text-slate-500">
            <Spinner size="sm" />
            <span>Processing…</span>
          </div>
        )}
      </div>
    </section>
  );
}
