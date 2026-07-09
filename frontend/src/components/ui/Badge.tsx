import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

interface BadgeProps {
  /** Variants: default, secondary, destructive, outline, secondary */
  variant?: "default" | "secondary" | "destructive" | "outline" | "secondary";
  /** Indicates if the badge is a dot */
  isDot?: boolean;
  className?: string;
  children: ReactNode;
}

/**
 * A small count or status indicator.
 */
export function Badge({
  variant = "default",
  isDot = false,
  className,
  children,
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border font-medium text-xs text-slate-800",
        {
          "bg-blue-500 text-white": variant === "default",
          "bg-slate-500 text-white": variant === "secondary",
          "bg-red-500 text-white": variant === "destructive",
          "border border-slate-300 bg-white text-slate-800": variant === "outline",
          "bg-slate-300 text-slate-800": variant === "secondary",
        },
        !isDot && "px-2.5 py-0.5",
        isDot && "h-2 w-2",
        className
      )}
    >
      {children}
    </span>
  );
}