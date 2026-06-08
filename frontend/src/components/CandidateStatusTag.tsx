import { Tag } from 'antd';
import { CANDIDATE_STATUSES } from '../types/candidate';

interface Props {
  status: string;
}

export default function CandidateStatusTag({ status }: Props) {
  const config = CANDIDATE_STATUSES[status];
  if (!config) return <Tag>{status}</Tag>;

  const colorMap: Record<string, string> = {
    default: 'default',
    processing: 'processing',
    success: 'success',
    error: 'error',
  };

  return <Tag color={colorMap[config.color] || 'default'}>{config.label}</Tag>;
}
