import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/cn";
import type { MTOItem, MTOResult } from "@/types/api";
import { MetadataCard } from "./MetadataCard";
import { SummaryCard } from "./SummaryCard";
import { MTOTable } from "./MTOTable";

interface ResultsDashboardProps {
  result: MTOResult;
  warnings: string[];
  mockMode: boolean;
  fileName: string;
  onDownloadCSV: () => Promise<void>;

  uploadedAt: string | null;
  processingMs: number;
  aiProvider: "gemini" | "mock";
}

/**
 * Main dashboard to display MTO results including metadata, summary, and data table.
 */
export function ResultsDashboard({
  result,
  warnings,
  mockMode,
  fileName,
  onDownloadCSV,
  uploadedAt,
  processingMs,
  aiProvider,
}: ResultsDashboardProps) {
  return (
    <div className="space-y-6">
      {/* Mock mode badge */}
      {mockMode && (
        <div className="mb-4 flex justify-end">
          <Badge variant="secondary">Mock Mode</Badge>
        </div>
      )}

      {/* Metadata Card */}
      <MetadataCard
        drawingNumber={result.metadata.drawing_number}
        lineNumber={result.metadata.line_number}
        revision={result.metadata.revision}
        sheet={result.metadata.sheet}
        project={result.metadata.project}
        service={result.metadata.service}
        uploadedAt={uploadedAt}
        processingMs={processingMs}
        aiProvider={aiProvider}
      />

      {/* Summary Cards */}
      <SummaryCard
        totalItems={result.summary.total_items}
        totalPipeLengthM={result.summary.total_pipe_length_m}
        categoryCounts={result.summary.category_counts as Record<string, number>}
        averageConfidence={result.summary.average_confidence}
      />

      {/* Warnings */}
      {warnings.length > 0 && (
        <Card className="border-l-4 border-yellow-400 bg-yellow-50 p-4">
          <h3 className="mb-2 font-medium text-slate-800">Processing Notes</h3>
          <ul className="list-inside list-disc space-y-1 text-sm text-slate-700">
            {warnings.map((warning, index) => (
              <li key={index}>{warning}</li>
            ))}
          </ul>
        </Card>
      )}

      {/* MTO Table */}
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <MTOTable items={result.items} />
      </div>

      {/* Download Button */}
      <div className="mt-6 flex justify-end">
        <button
          onClick={onDownloadCSV}
          className="px-6 py-3 text-sm font-medium transition-colors"
          // In a real app, this would be disabled during download
        >
          Download CSV ({result.summary.total_items} items)
        </button>
      </div>
    </div>
  );
}
