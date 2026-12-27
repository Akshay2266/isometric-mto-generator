"use client";

import { cn } from "@/lib/cn";
import type { SampleDrawing } from "@/lib/samples";

interface SampleDrawingsProps {
  samples: readonly SampleDrawing[];
  /** Currently selected sample id, if any. */
  selectedId: string | null;
  /** True while a sample is being loaded or a drawing is being processed. */
  disabled?: boolean;
  /** Called when the user picks a sample. */
  onSelect: (sample: SampleDrawing) => void;
}

/**
 * Gallery of built-in sample drawings, so visitors without a drawing at hand
 * can try the full pipeline with one click.
 */
export function SampleDrawings({
  samples,
  selectedId,
  disabled = false,
  onSelect,
}: SampleDrawingsProps) {
  return (
    <div className="grid grid-cols-5 gap-2">
      {samples.map((sample) => {
        const isSelected = sample.id === selectedId;
        return (
          <button
            key={sample.id}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(sample)}
            aria-pressed={isSelected}
            className={cn(
              "group flex flex-col overflow-hidden rounded-lg border bg-white text-left transition-all",
              "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600",
              "disabled:cursor-not-allowed disabled:opacity-60",
              isSelected
                ? "border-blue-600 ring-2 ring-blue-600/30"
                : "border-slate-200 hover:border-blue-400 hover:shadow-sm",
            )}
          >
            <div className="relative aspect-[4/3] w-full overflow-hidden border-b border-slate-100 bg-slate-50">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={sample.previewUrl}
                alt={`${sample.title} preview`}
                className="h-full w-full object-contain"
                loading="lazy"
              />
              {isSelected && (
                <span className="absolute top-2 right-2 rounded-full bg-blue-600 px-2 py-0.5 text-[11px] font-semibold text-white shadow">
                  Selected
                </span>
              )}
            </div>
            <div className="flex flex-1 flex-col gap-0.5 p-2">
              <p className="text-xs font-semibold leading-snug text-slate-900">{sample.title}</p>
              <p className="line-clamp-2 text-[10px] leading-snug text-slate-600">
                {sample.description}
              </p>
              <p className="mt-auto truncate pt-1 text-[10px] text-slate-400">
                {sample.drawingNumber}
              </p>
            </div>
          </button>
        );
      })}
    </div>
  );
}
