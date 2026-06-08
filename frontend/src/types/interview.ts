export interface Interview {
  id: number;
  candidate_id: number;
  round_type: string;
  round_name: string;
  interviewer: string;
  interview_time: string | null;
  transcript_text: string;
  recommendation: string;
  total_score: number | null;
  ai_result_json: string;
  ai_report_markdown: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface InterviewCreate {
  round_type: 'first' | 'second' | 'final';
  round_name?: string;
  interviewer?: string;
  interview_time?: string | null;
  transcript_text: string;
}

export const ROUND_TYPES = [
  { label: '初试', value: 'first' },
  { label: '复试', value: 'second' },
  { label: '终试', value: 'final' },
] as const;
