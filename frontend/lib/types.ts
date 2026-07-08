export type Category =
  | "PIPE"
  | "FITTING"
  | "FLANGE"
  | "VALVE"
  | "GASKET"
  | "BOLT"
  | "SUPPORT"
  | "INSTRUMENT"
  | "OTHER";

export interface MtoItem {
  item_no: number;
  category: Category;
  description: string;
  size_nps: string;
  schedule_rating: string | null;
  material_spec: string | null;
  end_type: string | null;
  quantity: number;
  unit: string;
  length_m: number | null;
  confidence: number;
  remarks: string;
}

export interface DrawingMeta {
  drawing_no: string | null;
  revision: string | null;
  line_number: string | null;
  nps: string | null;
  material_class: string | null;
  service: string | null;
}

export interface MtoSummary {
  total_pipe_length_m: number;
  fittings: number;
  flanges: number;
  valves: number;
  gaskets: number;
  bolt_sets: number;
  supports: number;
  field_welds: number;
}

export interface DetectionBox {
  label: string;
  category: Category;
  box_2d: [number, number, number, number];
}

export interface MtoResult {
  drawing_meta: DrawingMeta;
  items: MtoItem[];
  summary: MtoSummary;
  detections: DetectionBox[];
  source: "gemini" | "mock";
  warnings: string[];
}

export type JobStatus = "queued" | "processing" | "done" | "error";
export type JobStage = "preprocess" | "evidence" | "extract" | "validate";

export interface JobResponse {
  job_id: string;
  status: JobStatus;
  filename: string;
  stage: JobStage | null;
  result: MtoResult | null;
  error: string | null;
}
