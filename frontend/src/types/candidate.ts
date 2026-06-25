export interface Candidate {
  id: number;
  name: string;
  phone: string;
  email: string;
  gender: string;
  age: number | null;
  city: string;
  current_company: string;
  target_position: string;
  position_type: string;
  source: string;
  status: string;
  classification: string;
  total_score: number | null;
  resume_count?: number;
  resume_report_count?: number;
  interview_count?: number;
  interview_report_count?: number;
  latest_interview_round?: string;
  created_at: string;
  updated_at: string;
}

export interface CandidateCreate {
  name: string;
  phone?: string;
  email?: string;
  gender?: string;
  age?: number | null;
  city?: string;
  current_company?: string;
  target_position?: string;
  position_type?: string;
  source?: string;
}

export interface CandidateUpdate {
  name?: string;
  phone?: string;
  email?: string;
  gender?: string;
  age?: number | null;
  city?: string;
  current_company?: string;
  target_position?: string;
  position_type?: string;
  source?: string;
  status?: string;
}

export interface CandidateListResponse {
  items: Candidate[];
  total: number;
  page: number;
  page_size: number;
}

export interface TimelineEvent {
  id: number;
  action: string;
  target_type: string;
  target_id: number | null;
  description: string;
  created_at: string;
}

export const POSITION_TYPES = [
  { label: '销售', value: 'sales' },
  { label: '交付', value: 'delivery' },
  { label: '研发', value: 'development' },
] as const;

export const CANDIDATE_STATUSES: Record<string, { label: string; color: string }> = {
  new: { label: '新创建', color: 'default' },
  resume_uploaded: { label: '已上传简历', color: 'processing' },
  resume_screened: { label: '简历已筛选', color: 'success' },
  interview_first: { label: '初试中', color: 'processing' },
  interview_second: { label: '复试中', color: 'processing' },
  interview_final: { label: '终试中', color: 'processing' },
  offer: { label: '已发Offer', color: 'success' },
  hired: { label: '已入职', color: 'success' },
  rejected: { label: '已淘汰', color: 'error' },
};
