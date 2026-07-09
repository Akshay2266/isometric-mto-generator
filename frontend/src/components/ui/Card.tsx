import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

interface CardProps {
  className?: string;
  children: ReactNode;
}

/**
 * A flexible container for grouping related content.
 * Provides consistent padding, border radius, and background.
 */
export function Card({
  className,
  children,
}: CardProps) {
  return (
    <div className={cn("bg-white rounded-lg border border-slate-200", className)}>
      {children}
    </div>
  );
}