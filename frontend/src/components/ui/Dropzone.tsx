import React from "react";
import type { ChangeEvent, DragEvent } from "react";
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
 * A file dropzone with drag-and-drop support, validation, and a large preview.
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
  const [previewUrl, setPreviewUrl] = React.useState<string | null>(null);

  const inputRef = React.useRef<HTMLInputElement>(null);

  // Create (and revoke) an object URL whenever the selected image changes.
  React.useEffect(() => {
    if (!file || !file.type.startsWith("image/")) {
      setPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => {
      URL.revokeObjectURL(url);
    };
  }, [file]);

  const openFilePicker = () => {
    if (!isDisabled) inputRef.current?.click();
  };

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
    if (isDisabled) return;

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
    setValidationError(null);
    onFileRemove?.();
  };

  // --- Preview logic ---------------------------------------------------------

  const isPdf = file?.type === "application/pdf" || file?.name.toLowerCase().endsWith(".pdf");

  const uploadIcon = (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
      strokeWidth={1.5}
      stroke="currentColor"
      className="h-10 w-10 text-slate-400 transition-colors group-hover:text-blue-600"
      aria-hidden="true"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5"
      />
    </svg>
  );

  const pdfIcon = (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
      strokeWidth={1.5}
      stroke="currentColor"
      className="h-24 w-24 text-red-500"
      aria-hidden="true"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9z"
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
        isDisabled && "cursor-not-allowed opacity-70",
        !file && !isDisabled && "cursor-pointer",
      )}
    >
      <input
        ref={inputRef}
        type="file"
        accept={ALLOWED_EXTENSIONS.join(",")}
        disabled={isDisabled}
        onChange={handleFileSelect}
        className="hidden"
        aria-label="Upload drawing file"
      />

      <div className="flex w-full flex-col items-center gap-4">
        {!file ? (
          /* No file yet — the whole area is a clickable upload target. */
          <button
            type="button"
            onClick={openFilePicker}
            disabled={isDisabled}
            className="group flex w-full flex-col items-center gap-3 rounded-md py-6 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed"
          >
            <div className="rounded-lg border border-slate-300 p-4 transition-colors group-hover:border-blue-500 group-hover:bg-blue-50">
              {uploadIcon}
            </div>
            <span className="text-base font-medium text-slate-700 group-hover:text-blue-700">
              Click to upload a drawing
            </span>
            <span className="text-sm text-slate-500">
              or drag &amp; drop it anywhere in this area
            </span>
            <span className="text-xs text-slate-400">
              Supported: {ALLOWED_EXTENSIONS.join(", ")} · Max: {formatBytes(MAX_FILE_SIZE)}
            </span>
          </button>
        ) : (
          <>
            {/* Large preview */}
            {previewUrl ? (
              <img
                src={previewUrl}
                alt={`Preview of ${file.name}`}
                className="max-h-[520px] w-full rounded-lg border border-slate-200 bg-white object-contain"
              />
            ) : (
              <div className="flex w-full flex-col items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white py-10">
                {pdfIcon}
                <span className="text-sm text-slate-500">
                  {isPdf ? "PDF drawing" : "File selected"}
                </span>
              </div>
            )}

            {/* File info */}
            <div className="w-full text-center">
              <p className="truncate font-medium text-slate-900">{file.name}</p>
              <p className="mt-0.5 text-xs text-slate-500">{formatBytes(file.size)}</p>
            </div>

            {/* Actions when file is selected */}
            {!isDisabled && (
              <div className="flex w-full items-center justify-center gap-2">
                <button
                  type="button"
                  onClick={openFilePicker}
                  className="rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-blue-700"
                >
                  Change File
                </button>
                <button
                  type="button"
                  onClick={handleRemove}
                  className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50"
                >
                  Remove
                </button>
              </div>
            )}
          </>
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
