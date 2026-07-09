"use client";

import { useState } from "react";
import { UploadForm } from "@/components/upload/UploadForm";
import { useMtoGeneration } from "@/hooks/useMtoGeneration";
import { ResultsDashboard } from "@/components/results/ResultsDashboard";
import { cn } from "@/lib/cn";
import { Alert } from "@/components/ui/Alert";
import { downloadCsv } from "@/services/mtoService";

export default function Home() {
  const {
    status,
    progress,
    result,
    error,
    warnings,
    mockMode,
    fileName,
    uploadFile,
    reset,
    uploadedAt,
    processingMs,
    aiProvider,
  } = useMtoGeneration();

  const [alertOpen, setAlertOpen] = useState(false);
  const [alertMessage, setAlertMessage] = useState("");
  const [isDownloadingCsv, setIsDownloadingCsv] = useState(false);

  const handleUploadStart = async (file: File) => {
    setAlertOpen(false);
    await uploadFile(file);
  };

  const handleUploadError = (errorMessage: string) => {
    setAlertMessage(errorMessage);
    setAlertOpen(true);
  };

  const handleDownloadCSV = async () => {
    if (!result || isDownloadingCsv) return;

    setIsDownloadingCsv(true);
    setAlertOpen(false);

    try {
      const base = (fileName ?? "mto").replace(/\.[^/.]+$/, "") || "mto";
      await downloadCsv(result, `${base}.csv`);
    } catch (err) {
      setAlertMessage(
        "Failed to download CSV: " + (err instanceof Error ? err.message : "Unknown error"),
      );
      setAlertOpen(true);
    } finally {
      setIsDownloadingCsv(false);
    }
  };

  return (
    <main className="container mx-auto max-w-4xl px-4 py-8">
      <header className="mb-12 text-center">
        <h1 className="mb-2 text-3xl font-bold text-slate-900">Isometric MTO Generator</h1>
        <p className="text-slate-600">
          Upload a piping isometric drawing (PNG, JPG, or PDF) to extract a structured Material
          Take-Off.
        </p>
      </header>

      {/* Alert for errors */}
      <Alert
        open={alertOpen}
        onOpenChange={(open) => setAlertOpen(open)}
        variant="destructive"
        title="Error"
        description={alertMessage}
      />

      <div className="space-y-8">
        {/* Upload Section */}
        <section>
          <h2 className="mb-4 text-xl font-semibold text-slate-800">Upload Drawing</h2>
          <UploadForm
            onUploadStart={handleUploadStart}
            onUploadSuccess={() => {
              // success is driven by hook state
            }}
            onUploadError={handleUploadError}
            status={status}
            progress={progress}
            error={error ?? undefined}
          />
        </section>

        {/* Results Section */}
        {result && (
          <>
            <section>
              <h2 className="mb-4 text-xl font-semibold text-slate-800">Results</h2>
              <ResultsDashboard
                result={result}
                warnings={warnings}
                mockMode={mockMode}
                fileName={fileName}
                onDownloadCSV={handleDownloadCSV}
                uploadedAt={uploadedAt}
                processingMs={processingMs}
                aiProvider={aiProvider}
              />
            </section>

            {/* Actions */}
            <div className="flex justify-center space-x-3">
              <button
                onClick={reset}
                className={cn(
                  "px-4 py-2 text-sm font-medium transition-colors",
                  "rounded border border-slate-300 hover:bg-slate-50",
                  status === "success" || status === "error"
                    ? "bg-white text-slate-800"
                    : "text-slate-500",
                )}
              >
                {status === "success" || status === "error" ? "Start Over" : "Reset"}
              </button>
              {result && (
                <button
                  onClick={handleDownloadCSV}
                  disabled={status !== "success" || isDownloadingCsv}
                  className={cn(
                    "px-4 py-2 text-sm font-medium transition-colors",
                    "bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50",
                    status === "success" ? "" : "opacity-50",
                  )}
                >
                  {isDownloadingCsv
                    ? "Downloading..."
                    : status === "success"
                      ? "Download CSV"
                      : "Preparing..."}
                </button>
              )}
            </div>
          </>
        )}
      </div>
    </main>
  );
}
