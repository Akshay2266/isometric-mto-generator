"use client";

import { useCallback, useState } from "react";
import { UploadForm } from "@/components/upload/UploadForm";
import { SampleDrawings } from "@/components/upload/SampleDrawings";
import { useMtoGeneration } from "@/hooks/useMtoGeneration";
import { ResultsDashboard } from "@/components/results/ResultsDashboard";
import { cn } from "@/lib/cn";
import { Alert } from "@/components/ui/Alert";
import { downloadCsv } from "@/services/mtoService";
import { SAMPLE_DRAWINGS, loadSampleFile } from "@/lib/samples";
import type { SampleDrawing } from "@/lib/samples";

export default function Home() {
  const {
    status,
    progress,
    result,
    error,
    warnings,
    mockMode,
    fileName,
    logs,
    uploadFile,
    reset,
    uploadedAt,
    processingMs,
    aiProvider,
  } = useMtoGeneration();

  const [alertOpen, setAlertOpen] = useState(false);
  const [alertMessage, setAlertMessage] = useState("");
  const [isDownloadingCsv, setIsDownloadingCsv] = useState(false);
  const [selectedSampleId, setSelectedSampleId] = useState<string | null>(null);
  const [activeSample, setActiveSample] = useState<SampleDrawing | null>(null);

  const isBusy = status === "uploading" || status === "processing";

  const handleUploadStart = async (file: File) => {
    setAlertOpen(false);
    await uploadFile(file);
  };

  const handleUploadError = (errorMessage: string) => {
    setAlertMessage(errorMessage);
    setAlertOpen(true);
  };

  const handleStartOver = () => {
    reset();
    setSelectedSampleId(null);
    setActiveSample(null);
  };

  const handleSampleSelect = useCallback(
    async (sample: SampleDrawing) => {
      if (isBusy) return;
      setAlertOpen(false);
      setSelectedSampleId(sample.id);
      setActiveSample(sample);

      // Reset any previous run, then immediately upload the chosen sample.
      reset();
      try {
        const file = await loadSampleFile(sample);
        await uploadFile(file);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Could not load the sample drawing.";
        setAlertMessage(message);
        setAlertOpen(true);
      }
    },
    [isBusy, reset, uploadFile],
  );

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
      <header className="mb-10 text-center">
        <h1 className="mb-2 text-3xl font-bold text-slate-900">Isometric MTO Generator</h1>
        <p className="mx-auto max-w-2xl text-sm leading-relaxed text-slate-600">
          Turns a piping isometric drawing into an editable Material Take-Off — extracting pipe,
          fittings, flanges, valves and more with AI, shown on screen and exportable to CSV.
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
        {/* Sample Drawings Section */}
        <section>
          <div className="mb-4 flex items-baseline justify-between gap-4">
            <h2 className="text-xl font-semibold text-slate-800">Sample Drawings</h2>
            <span className="text-sm text-slate-500">No drawing handy? Pick one to try it</span>
          </div>
          <SampleDrawings
            samples={SAMPLE_DRAWINGS}
            selectedId={selectedSampleId}
            disabled={isBusy}
            onSelect={handleSampleSelect}
          />
        </section>

        {/* Upload Section */}
        <section>
          <h2 className="mb-4 text-xl font-semibold text-slate-800">Upload Drawing</h2>
          <UploadForm
            onUploadStart={handleUploadStart}
            onUploadSuccess={() => {
              // success is driven by hook state
            }}
            onUploadError={handleUploadError}
            onReset={handleStartOver}
            status={status}
            progress={progress}
            error={error ?? undefined}
            logs={logs}
          />
        </section>

        {/* Large preview of the selected sample drawing */}
        {activeSample && (
          <section>
            <div className="mb-4 flex items-baseline justify-between gap-4">
              <h2 className="text-xl font-semibold text-slate-800">Selected Drawing</h2>
              <span className="text-sm text-slate-500">{activeSample.title}</span>
            </div>
            <div className="overflow-hidden rounded-lg border border-slate-200 bg-white p-2">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={activeSample.previewUrl}
                alt={`${activeSample.title} — ${activeSample.description}`}
                className="mx-auto max-h-[360px] w-1/2 object-contain"
              />
            </div>
            <p className="mt-2 text-center text-xs text-slate-500">
              {activeSample.description} · {activeSample.drawingNumber} · Line{" "}
              {activeSample.lineNumber}
            </p>
          </section>
        )}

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
                onClick={handleStartOver}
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
