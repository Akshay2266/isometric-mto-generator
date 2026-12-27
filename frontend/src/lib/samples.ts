/**
 * Built-in sample drawings for the demo site.
 *
 * The files live in `public/sample_drawings/` (copied from the repo-level
 * `sample_drawings/` folder). Each sample has a PDF that is uploaded to the
 * backend and a PNG rendering used for the in-UI preview.
 */

export interface SampleDrawing {
  id: string;
  title: string;
  description: string;
  drawingNumber: string;
  lineNumber: string;
  /** Public URL of the PDF that gets uploaded for extraction. */
  pdfUrl: string;
  /** Public URL of the PNG preview shown in the UI. */
  previewUrl: string;
  /** Filename presented to the backend. */
  fileName: string;
}

export const SAMPLE_DRAWINGS: readonly SampleDrawing[] = [
  {
    id: "basic-line",
    title: "Basic Pipe Isometric",
    description: "Straight run with elbows, reducer and terminal flange",
    drawingNumber: "DEMO ISO-001",
    lineNumber: "6-PW-101-CS150",
    pdfUrl: "/sample_drawings/01_basic_line.pdf",
    previewUrl: "/sample_drawings/01_basic_line.png",
    fileName: "01_basic_line.pdf",
  },
  {
    id: "branch-network",
    title: "Branched Piping Network",
    description: "Header with tee branch, valves, reducers and flanged ends",
    drawingNumber: "DEMO ISO-002",
    lineNumber: "8-FW-204-CS150",
    pdfUrl: "/sample_drawings/02_branch_network.pdf",
    previewUrl: "/sample_drawings/02_branch_network.png",
    fileName: "02_branch_network.pdf",
  },
  {
    id: "bom-table",
    title: "Piping Isometric with BOM",
    description: "Component callouts and item-numbered material take-off",
    drawingNumber: "DEMO ISO-003",
    lineNumber: "10-CHW-310-CS300",
    pdfUrl: "/sample_drawings/03_bom_table.pdf",
    previewUrl: "/sample_drawings/03_bom_table.png",
    fileName: "03_bom_table.pdf",
  },
  {
    id: "dense-annotations",
    title: "Detailed Engineering Isometric",
    description: "Weld IDs, support locations, elevations and instrument tags",
    drawingNumber: "DEMO ISO-004",
    lineNumber: "4-IA-415-SS316",
    pdfUrl: "/sample_drawings/04_dense_annotations.pdf",
    previewUrl: "/sample_drawings/04_dense_annotations.png",
    fileName: "04_dense_annotations.pdf",
  },
  {
    id: "multisheet",
    title: "Multi-Sheet Piping Isometric",
    description: "Sheet continuation, split line references and cross-sheet BOM",
    drawingNumber: "DEMO ISO-005",
    lineNumber: "12-CW-520-CS150",
    pdfUrl: "/sample_drawings/05_multisheet.pdf",
    previewUrl: "/sample_drawings/05_multisheet.png",
    fileName: "05_multisheet.pdf",
  },
] as const;

/** Fetch a sample PDF and wrap it as a File ready for upload. */
export async function loadSampleFile(sample: SampleDrawing): Promise<File> {
  const response = await fetch(sample.pdfUrl);
  if (!response.ok) {
    throw new Error(`Could not load sample drawing "${sample.title}" (${response.status}).`);
  }
  const blob = await response.blob();
  return new File([blob], sample.fileName, { type: "application/pdf" });
}
