import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/cn";
import { formatLength, formatConfidence } from "@/lib/format";

interface SummaryCardProps {
  title?: string;
  totalItems: number;
  totalPipeLengthM: number;
  categoryCounts: Record<string, number>;
  averageConfidence: number;
}

/**
 * Card to display summary statistics of the MTO.
 */
export function SummaryCard({
  title = "Summary Statistics",
  totalItems,
  totalPipeLengthM,
  categoryCounts,
  averageConfidence,
}: SummaryCardProps) {
  return (
    <Card className="space-y-4">
      <h3 className="font-medium text-slate-800">{title}</h3>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-lg border p-4">
          <p className="text-sm text-slate-500">Total Components</p>
          <p className="text-2xl font-bold text-slate-800">{totalItems}</p>
        </div>
        <div className="rounded-lg border p-4">
          <p className="text-sm text-slate-500">Total Pipe Length</p>
          <p className="text-2xl font-bold text-slate-800">{formatLength(totalPipeLengthM)}</p>
        </div>
        <div className="rounded-lg border p-4">
          <p className="text-sm text-slate-500">Total Valves</p>
          <p className="text-2xl font-bold text-slate-800">{categoryCounts.Valve ?? 0}</p>
        </div>
        <div className="rounded-lg border p-4">
          <p className="text-sm text-slate-500">Total Fittings</p>
          <p className="text-2xl font-bold text-slate-800">{categoryCounts.Fitting ?? 0}</p>
        </div>
        <div className="col-span-2 rounded-lg border p-4 lg:col-span-4">
          <div className="flex items-center space-x-3">
            <p className="text-sm text-slate-500">Average Confidence</p>
            <div className="flex-1">
              <div className="h-2.5 w-full rounded-full bg-slate-200">
                <div
                  className="h-2.5 rounded-full bg-blue-600"
                  style={{ width: `${averageConfidence * 100}%` }}
                ></div>
              </div>
              <p className="mt-1 text-sm text-slate-600">{formatConfidence(averageConfidence)}</p>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
}
