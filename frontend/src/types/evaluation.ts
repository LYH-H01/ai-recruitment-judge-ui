export interface EvaluationVersion {
  id: number;
  candidate_id: number;
  target_type: string;
  target_id: number;
  version_no: number;
  source: string;
  input_snapshot_json: string;
  result_json: string;
  report_markdown: string;
  change_reason: string;
  created_by: number | null;
  created_at: string;
}
