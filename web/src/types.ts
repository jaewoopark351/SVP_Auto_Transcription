//20261210_kpopmodder: 채보 작업의 입력·진행·결과를 Python 브리지와 같은 형식으로 읽는다.
export type InputKind = "svp" | "wav" | "output";
export type ExportKind = "svp" | "report";
export type Phase = "idle" | "running" | "cancelling" | "done" | "failed" | "cancelled";

export interface Review {
  start: number;
  end: number;
  reason: string;
  reasons?: string[];
}

export interface Result {
  svp_path: string;
  report_path: string;
  original_wav: string;
  previews: Record<string, string>;
  reviews: Review[];
  stats: {
    corrected_notes: number;
    new_notes: number;
    new_tracks: number;
    review_count: number;
    review_duration: number;
  };
}

export interface Snapshot {
  svp: string;
  wav: string;
  output: string;
  phase: Phase;
  progress: number;
  message: string;
  jobId: string | null;
  result: Result | null;
}

export interface DesktopApi {
  snapshot(): Promise<Snapshot>;
  choose(kind: InputKind): Promise<Snapshot>;
  start(): Promise<Snapshot>;
  cancel(): Promise<Snapshot>;
  export_file(kind: ExportKind): Promise<Snapshot>;
}
