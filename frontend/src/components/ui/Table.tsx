import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { Spinner } from "@/components/ui/Spinner";

interface Column<T> {
  accessor: keyof T;
  header: string;
  Cell?: (value: T[keyof T], row: T) => ReactNode;
}

interface TableProps<T> {
  columns: Column<T>[];
  data: T[];
  loading?: boolean;
  emptyMessage?: string;
  className?: string;
}

/**
 * A flexible table component with sticky header, scrollable body, and loading/empty states.
 */
export function Table<T>({
  columns,
  data,
  loading = false,
  emptyMessage = "No data available",
  className,
}: TableProps<T>) {
  if (loading) {
    return (
      <div className={cn("relative overflow-hidden", className)}>
        <div className="h-[500px] overflow-y-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="sticky top-0 z-10 border-b bg-white">
              <tr>
                {columns.map((column) => (
                  <th
                    key={`${String(column.accessor)}-header`}
                    className={cn(
                      "px-6 py-3 text-left text-xs font-medium tracking-wider text-slate-500 uppercase",
                    )}
                  >
                    {column.header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {/* Render skeleton rows */}
              {Array.from({ length: 5 }).map((_, index) => (
                <tr key={`skeleton-${index}`} className="hover:bg-slate-50">
                  {columns.map((_, colIndex) => (
                    <td key={colIndex} className="px-6 py-4 whitespace-nowrap">
                      <div className="h-4 w-32 animate-pulse rounded bg-slate-200" />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  if (data.length === 0) {
    return (
      <div className={cn("relative overflow-hidden", className)}>
        <div className="flex h-[500px] items-center justify-center overflow-y-auto py-12">
          <p className="text-center text-slate-500">{emptyMessage}</p>
        </div>
      </div>
    );
  }

  return (
    <div className={cn("relative overflow-hidden", className)}>
      <div className="h-[500px] overflow-y-auto">
        <table className="min-w-full divide-y divide-slate-200">
          <thead className="sticky top-0 z-10 border-b bg-white">
            <tr>
              {columns.map((column) => (
                <th
                  key={`${String(column.accessor)}-header`}
                  className={cn(
                    "px-6 py-3 text-left text-xs font-medium tracking-wider text-slate-500 uppercase",
                  )}
                >
                  {column.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {data.map((row, rowIndex) => (
              <tr
                key={rowIndex}
                className={cn("hover:bg-slate-50", rowIndex % 2 === 1 && "bg-slate-50")}
              >
                {columns.map((column, colIndex) => {
                  const value = row[column.accessor];
                  const cellContent: ReactNode = column.Cell
                    ? column.Cell(value, row)
                    : value === null || value === undefined
                      ? "—"
                      : typeof value === "string" ||
                          typeof value === "number" ||
                          typeof value === "boolean"
                        ? String(value)
                        : // for objects/arrays/functions, ensure we always return a ReactNode-safe value
                          String(value);
                  return (
                    <td
                      key={colIndex}
                      className="px-6 py-4 text-sm whitespace-nowrap text-slate-700"
                    >
                      {cellContent}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
