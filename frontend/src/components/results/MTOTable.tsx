import { Table } from "@/components/ui/Table";
import type { MTOItem, Unit, EndType } from "@/types/api";
import { formatLength, formatConfidence } from "@/lib/format";

interface MTOTableProps {
  items: MTOItem[];
}

/**
 * Table to display the Material Take-Off items.
 */
export function MTOTable({ items }: MTOTableProps) {
  const endTypeMap: Record<Exclude<EndType, null>, string> = {
    BW: "Butt Weld",
    SW: "Socket Weld",
    THD: "Threaded",
    FLGD: "Flanged",
    PE: "Plain End",
    Unknown: "Unknown",
  };

  const unitMap: Record<Exclude<Unit, null>, string> = {
    EA: "Each",
    M: "Meter",
    SET: "Set",
    NO: "Number",
  };

  const columns: Array<{
    accessor: keyof MTOItem;
    header: string;
    Cell?: (value: MTOItem[keyof MTOItem]) => React.ReactNode;
  }> = [
    { accessor: "item_number", header: "Item #" },
    {
      accessor: "category",
      header: "Category",
      Cell: (value) => {
        const category = value as MTOItem["category"];
        return category.charAt(0).toUpperCase() + category.slice(1);
      },
    },
    { accessor: "description", header: "Description" },
    { accessor: "pipe_size", header: "Size" },
    { accessor: "material", header: "Material" },
    { accessor: "schedule", header: "Schedule" },
    {
      accessor: "end_type",
      header: "End Type",
      Cell: (value) => {
        const endType = value as MTOItem["end_type"];
        return endType ? endTypeMap[endType] : "—";
      },
    },
    { accessor: "quantity", header: "Quantity" },
    {
      accessor: "unit",
      header: "Unit",
      Cell: (value) => {
        const unit = value as MTOItem["unit"];
        return unit ? unitMap[unit] : "—";
      },
    },
    {
      accessor: "length_m",
      header: "Length (m)",
      Cell: (value) => {
        const length = value as MTOItem["length_m"];
        return length !== null ? `${length} m` : "—";
      },
    },
    {
      accessor: "confidence",
      header: "Confidence",
      Cell: (value) => {
        const confidence = value as MTOItem["confidence"];
        return (
          <span className="flex items-center space-x-2">
            <div className="h-0.5 w-8 rounded bg-slate-200">
              <div
                className="h-0.5 rounded bg-blue-600"
                style={{ width: `${confidence * 100}%` }}
              />
            </div>
            <span className="text-xs text-slate-600">{Math.round(confidence * 100)}%</span>
          </span>
        );
      },
    },
    { accessor: "remarks", header: "Remarks" },
  ];

  return (
    <div className="space-y-4">
      <Table<MTOItem> columns={columns as any} data={items} />
    </div>
  );
}
