import apiClient from './client';
import type { Interview, InterviewCreate } from '../types/interview';

export async function createInterview(candidateId: number, interview: InterviewCreate): Promise<Interview> {
  const { data } = await apiClient.post(`/candidates/${candidateId}/interviews`, interview);
  return data;
}

export async function getInterviews(candidateId: number): Promise<Interview[]> {
  const { data } = await apiClient.get(`/candidates/${candidateId}/interviews`);
  return data;
}

export async function getInterview(candidateId: number, interviewId: number): Promise<Interview> {
  const { data } = await apiClient.get(`/candidates/${candidateId}/interviews/${interviewId}`);
  return data;
}

export async function evaluateInterview(candidateId: number, interviewId: number, positionType?: string): Promise<{ task_id: number; status: string; message: string }> {
  const { data } = await apiClient.post(`/candidates/${candidateId}/interviews/${interviewId}/evaluate`, {
    position_type: positionType,
  });
  return data;
}

export async function deleteInterview(candidateId: number, interviewId: number): Promise<void> {
  await apiClient.delete(`/candidates/${candidateId}/interviews/${interviewId}`);
}
