import apiClient from './client';
import type { Resume, ResumeUploadResponse } from '../types/resume';

export async function uploadResume(candidateId: number, file: File): Promise<ResumeUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  const { data } = await apiClient.post(`/candidates/${candidateId}/resumes/upload`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function getResumes(candidateId: number): Promise<Resume[]> {
  const { data } = await apiClient.get(`/candidates/${candidateId}/resumes`);
  return data;
}

export async function getResume(candidateId: number, resumeId: number): Promise<Resume> {
  const { data } = await apiClient.get(`/candidates/${candidateId}/resumes/${resumeId}`);
  return data;
}

export async function analyzeResume(candidateId: number, resumeId: number, positionType?: string): Promise<{ task_id: number; status: string; message: string }> {
  const { data } = await apiClient.post(`/candidates/${candidateId}/resumes/${resumeId}/analyze`, {
    position_type: positionType,
  });
  return data;
}

export async function deleteResume(candidateId: number, resumeId: number): Promise<void> {
  await apiClient.delete(`/candidates/${candidateId}/resumes/${resumeId}`);
}
