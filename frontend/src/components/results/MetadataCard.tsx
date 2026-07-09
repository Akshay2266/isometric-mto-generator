import type { ReactNode } from "react";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/cn";
import { formatTimestamp } from "@/lib/format";

interface MetadataCardProps {
  title?: string;
  drawingNumber: string | null;
  lineNumber: string | null;
  revision: string | null;
  sheet: string | null;
  project: string | null;
  service: string | null;
  uploadedAt: string | null; // ISO timestamp
  processingMs: number;
  aiProvider: "gemini" | "mock";
}

/**
 * Card to display drawing metadata and processing information.
 */
export function MetadataCard({
  title = "Drawing Information",
  drawingNumber,
  lineNumber,
  revision,
  sheet,
  project,
  service,
  uploadedAt,
  processingMs,
  aiProvider,
}: MetadataCardProps) {
  return (
    <Card className="space-y-4">
      <h3 className="font-medium text-slate-800">{title}</h3>
      <div className="space-y-2 text-sm">
        <div className="flex items-start">
          <span className="w-20 text-slate-500">Drawing #:</span>
          <span className="font-mono">{drawingNumber || "—"}</span>
        </div>
        <div className="flex items-start">
          <span className="w-20 text-slate-500">Line:</span>
          <span className="font-mono">{lineNumber || "—"}</span>
        </div>
        <div className="flex items-start">
          <span className="w-20 text-slate-500">Revision:</span>
          <span className="font-mono">{revision || "—"}</span>
        </div>
        <div className="flex items-start">
          <span className="w-20 text-slate-500">Sheet:</span>
          <span className="font-mono">{sheet || "—"}</span>
        </div>
        <div className="flex items-start">
          <span className="w-20 text-slate-500">Project:</span>
          <span className="font-mono">{project || "—"}</span>
        </div>
        <div className="flex items-start">
          <span className="w-20 text-slate-500">Service:</span>
          <span className="font-mono">{service || "—"}</span>
        </div>
        <div className="flex items-start">
          <span className="w-20 text-slate-500">Uploaded:</span>
          <span className="font-mono">{uploadedAt ? formatTimestamp(uploadedAt) : "—"}</span>
        </div>
        <div className="flex items-start">
          <span className="w-20 text-slate-500">Processing:</span>
          <span className="font-mono">{processingMs} ms</span>
        </div>
        <div className="flex items-start">
          <span className="w-20 text-slate-500">AI Provider:</span>
          <span className="font-mono">
            <Badge variant={aiProvider === "gemini" ? "default" : "secondary"}>
              {aiProvider === "gemini" ? "Gemini" : "Mock"}
            </Badge>
          </span>
        </div>
      </div>
    </Card>
  );
}
