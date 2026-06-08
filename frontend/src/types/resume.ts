export interface Resume {
  id: number;
  candidate_id: number;
  file_asset_id: number | null;
  raw_text: string;
  position_type: string;
  classification: string;
  recommendation: string;
  total_score: number | null;
  ai_result_json: string;
  ai_report_markdown: string;
  skill_name: string;
  model_version: string;
  created_at: string;
  updated_at: string;
}

export interface ResumeUploadResponse {
  id: number;
  candidate_id: number;
  file_asset_id: number | null;
  original_name: string;
  created_at: string;
}

export const CLASSIFICATION_MAP: Record<string, { label: string; color: string }> = {
  '黑名单': { label: '黑名单', color: 'red' },
  '灰名单': { label: '灰名单', color: 'orange' },
  '白名单': { label: '白名单', color: 'green' },
};
