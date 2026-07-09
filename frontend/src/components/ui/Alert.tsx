import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

interface AlertProps {
  /** Variants: default, destructive, success */
  variant?: "default" | "destructive" | "success";
  /** Show the alert */
  open: boolean;
  /** Optional title */
  title?: string;
  /** Alert description */
  description: ReactNode;
  /** Optional action (e.g., a button to dismiss) */
  action?: ReactNode;
  /** Callback when the alert is dismissed */
  onOpenChange?: (open: boolean) => void;
}

/**
 * An alert dialog to display important messages to the user.
 */
export function Alert({
  variant = "default",
  open,
  title,
  description,
  action,
  onOpenChange,
}: AlertProps) {
  if (!open) return null;

  return (
    <div
      role="alert"
      aria-live="assertive"
      className={cn(
        "fixed inset-0 z-50 flex items-end pb-6 pointer-events-none",
        "sm:items-center sm:pb-0"
      )}
    >
      <div className={cn(
        "w-full max-w-xs p-4 space-y-2 sm:max-w-sm",
        "bg-white border border-slate-200 rounded-lg shadow-lg",
        {
          "border-red-500 bg-red-50": variant === "destructive",
          "border-green-500 bg-green-50": variant === "success",
          "border-slate-300 bg-slate-50": variant === "default",
        }
      )}>
        <div className="flex items-start space-x-4">
          {/* Icon */}
          <div className="flex h-5 w-5 flex-shrink-0 items-center justify-center">
            {variant === "destructive" && (
              <span className="h-4 w-4 text-red-600">
                {/* ✖️ */}
                <span aria-hidden="true">✖</span>
              </span>
            )}
            {variant === "success" && (
              <span className="h-4 w-4 text-green-600">
                {/* ✓ */}
                <span aria-hidden="true">✓</span>
              </span>
            )}
            {variant === "default" && (
              <span className="h-4 w-4 text-blue-600">
                {/* ⓘ */}
                <span aria-hidden="true">ⓘ</span>
              </span>
            )}
          </div>
          <div className="flex-1 space-y-2 text-sm text-slate-800">
            {title && (
              <h3 className="font-medium">{title}</h3>
            )}
            <p>{description}</p>
          </div>
        </div>
        {action && (
          <div className="flex items-center space-x-2 rtl:reverse">
            {action}
          </div>
        )}
      </div>
    </div>
  );
}