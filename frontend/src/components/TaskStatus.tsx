import { useEffect, useState, useRef } from 'react';
import { Tag, Button, Typography, Space } from 'antd';
import { ReloadOutlined } from '@ant-design/icons';
import { getAiTask, retryAiTask } from '../api/aiTasks';

const { Text } = Typography;

interface Props {
  taskId: number | null;
  onComplete?: () => void;
  onError?: (msg: string) => void;
}

export default function TaskStatus({ taskId, onComplete, onError }: Props) {
  const [status, setStatus] = useState<string>('');
  const [error, setError] = useState<string>('');
  const [polling, setPolling] = useState(false);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (!taskId) {
      setStatus('');
      return;
    }

    setStatus('pending');
    setError('');
    setPolling(true);

    timerRef.current = setInterval(async () => {
      try {
        const task = await getAiTask(taskId);
        setStatus(task.status);

        if (task.status === 'success') {
          setPolling(false);
          if (timerRef.current) clearInterval(timerRef.current);
          onComplete?.();
        } else if (task.status === 'failed') {
          setPolling(false);
          if (timerRef.current) clearInterval(timerRef.current);
          const errMsg = task.error_message || 'AI分析任务失败';
          setError(errMsg);
          onError?.(errMsg);
        }
      } catch {
        // Ignore polling errors
      }
    }, 2000);

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [taskId, onComplete, onError]);

  const handleRetry = async () => {
    if (!taskId) return;
    try {
      await retryAiTask(taskId);
      setStatus('pending');
      setError('');
      setPolling(true);
    } catch {
      // Handle error
    }
  };

  if (!taskId || !status) return null;

  const statusConfig: Record<string, { color: string; text: string }> = {
    pending: { color: 'default', text: '等待中' },
    running: { color: 'processing', text: '分析中...' },
    success: { color: 'success', text: '已完成' },
    failed: { color: 'error', text: '失败' },
    canceled: { color: 'warning', text: '已取消' },
  };

  const config = statusConfig[status] || { color: 'default', text: status };

  return (
    <Space>
      <Tag color={config.color}>{config.text}</Tag>
      {polling && <Text type="secondary" style={{ fontSize: 12 }}>任务处理中，请稍候...</Text>}
      {status === 'failed' && (
        <Button size="small" icon={<ReloadOutlined />} onClick={handleRetry}>
          重试
        </Button>
      )}
      {error && <Text type="danger" style={{ fontSize: 12 }}>{error}</Text>}
    </Space>
  );
}
