import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * Merge Tailwind class names with correct conflict resolution.
 *
 * `clsx` handles conditional/array/object class inputs; `tailwind-merge` then
 * dedupes conflicting Tailwind utilities (e.g. `px-2 px-4` → `px-4`). Used by
 * every UI primitive so callers can override styles predictably.
 */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}
