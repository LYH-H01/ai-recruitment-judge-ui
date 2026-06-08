import apiClient from './client';
import type { Candidate, CandidateCreate, CandidateUpdate, CandidateListResponse, TimelineEvent } from '../types/candidate';

export async function getCandidates(params: {
  page?: number;
  page_size?: number;
  position_type?: string;
  status?: string;
  classification?: string;
  keyword?: string;
  sort_by?: string;
  sort_order?: string;
}): Promise<CandidateListResponse> {
  const { data } = await apiClient.get('/candidates', { params });
  return data;
}

export async function getCandidate(id: number): Promise<Candidate> {
  const { data } = await apiClient.get(`/candidates/${id}`);
  return data;
}

export async function createCandidate(candidate: CandidateCreate): Promise<Candidate> {
  const { data } = await apiClient.post('/candidates', candidate);
  return data;
}

export async function updateCandidate(id: number, candidate: CandidateUpdate): Promise<Candidate> {
  const { data } = await apiClient.patch(`/candidates/${id}`, candidate);
  return data;
}

export async function getCandidateTimeline(id: number): Promise<{ candidate_id: number; events: TimelineEvent[] }> {
  const { data } = await apiClient.get(`/candidates/${id}/timeline`);
  return data;
}

export async function deleteCandidate(id: number): Promise<void> {
  await apiClient.delete(`/candidates/${id}`);
}
