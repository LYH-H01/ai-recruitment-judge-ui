import apiClient from './client';

export interface AiTask {
  id: number;
  task_type: string;
  candidate_id: number;
  target_type: string;
  target_id: number | null;
  position_type: string;
  round_type: string;
  status: string;
  request_payload_json: string;
  response_payload_json: string;
  normalized_result_json: string;
  error_message: string;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
  updated_at: string;
}

export async function getAiTask(taskId: number): Promise<AiTask> {
  const { data } = await apiClient.get(`/ai-tasks/${taskId}`);
  return data;
}

export async function retryAiTask(taskId: number): Promise<{ status: string; message: string }> {
  const { data } = await apiClient.post(`/ai-tasks/${taskId}/retry`);
  return data;
}
