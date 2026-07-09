import { cn } from "@/lib/cn";

type SpinnerSize = "sm" | "md" | "lg";

interface SpinnerProps {
  /** Visual size of the spinner. */
  size?: SpinnerSize;
  /** Additional class names applied to the spinner. */
  className?: string;
}

const SIZE_CLASSES: Record<SpinnerSize, string> = {
  sm: "h-4 w-4 border-2",
  md: "h-5 w-5 border-2",
  lg: "h-8 w-8 border-[3px]",
};

/**
 * A simple loading spinner that takes size pickup from Tailwind utilities and
 * uses `border-t-transparent` to create the rotating arc. Kept generic so
 * callers can wrap it in any palette.
 */
export function Spinner({ size = "md", className }: SpinnerProps) {
  return (
    <span
      role="status"
      aria-label="Loading"
      className={cn(
        "inline-block animate-spin rounded-full border-current border-t-transparent",
        SIZE_CLASSES[size],
        className,
      )}
    />
  );
}
