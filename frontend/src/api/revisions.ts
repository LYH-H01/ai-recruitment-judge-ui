import apiClient from './client';

export interface RevisionSession {
  id: number;
  candidate_id: number;
  target_type: string;
  target_id: number;
  status: string;
  created_by: number | null;
  created_at: string;
  updated_at: string;
}

export interface RevisionMessage {
  id: number;
  session_id: number;
  role: string;
  content: string;
  created_at: string;
}

export async function createRevisionSession(data: { candidate_id: number; target_type: string; target_id: number }): Promise<RevisionSession> {
  const { data: res } = await apiClient.post('/revisions', data);
  return res;
}

export async function addRevisionMessage(sessionId: number, data: { role: string; content: string }): Promise<RevisionMessage> {
  const { data: res } = await apiClient.post(`/revisions/${sessionId}/messages`, data);
  return res;
}

export async function getRevisionSession(sessionId: number): Promise<RevisionSession> {
  const { data } = await apiClient.get(`/revisions/${sessionId}`);
  return data;
}

export async function getRevisionMessages(sessionId: number): Promise<{ items: RevisionMessage[]; total: number }> {
  const { data } = await apiClient.get(`/revisions/${sessionId}/messages`);
  return data;
}

export async function applyRevision(sessionId: number): Promise<{ status: string; message: string }> {
  const { data } = await apiClient.post(`/revisions/${sessionId}/apply`);
  return data;
}
