import { useCallback, useEffect, useRef, useState } from 'react';
import { Tag, Button, Typography, Space } from 'antd';
import { ReloadOutlined } from '@ant-design/icons';
import { getAiTask, retryAiTask } from '../api/aiTasks';

const { Text } = Typography;

interface Props {
  taskId: number | null;
  onComplete?: () => void;
  onError?: (msg: string) => void;
}

const STATUS_CONFIG: Record<string, { color: string; text: string }> = {
  pending: { color: 'default', text: '\u7b49\u5f85\u4e2d' },
  running: { color: 'processing', text: '\u5206\u6790\u4e2d...' },
  success: { color: 'success', text: '\u5df2\u5b8c\u6210' },
  failed: { color: 'error', text: '\u5931\u8d25' },
  canceled: { color: 'warning', text: '\u5df2\u53d6\u6d88' },
};

export default function TaskStatus({ taskId, onComplete, onError }: Props) {
  const [status, setStatus] = useState<string>('');
  const [error, setError] = useState<string>('');
  const [polling, setPolling] = useState(false);
  const [stalled, setStalled] = useState(false);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    setPolling(false);
  }, []);

  const pollOnce = useCallback(async () => {
    if (!taskId) return;

    try {
      const task = await getAiTask(taskId);
      setStatus(task.status);
      const updatedAt = task.updated_at ? new Date(task.updated_at).getTime() : Date.now();
      setStalled(['pending', 'running'].includes(task.status) && Date.now() - updatedAt > 60_000);

      if (task.status === 'success') {
        stopPolling();
        setStalled(false);
        onComplete?.();
      } else if (task.status === 'failed') {
        stopPolling();
        setStalled(false);
        const errMsg = task.error_message || '\u0041\u0049\u5206\u6790\u4efb\u52a1\u5931\u8d25';
        setError(errMsg);
        onError?.(errMsg);
      }
    } catch {
      // Keep polling. Temporary network failures should not hide task state.
    }
  }, [taskId, stopPolling, onComplete, onError]);

  const startPolling = useCallback(() => {
    if (!taskId) return;

    stopPolling();
    setStatus('pending');
    setError('');
    setStalled(false);
    setPolling(true);
    void pollOnce();
    timerRef.current = setInterval(() => {
      void pollOnce();
    }, 2000);
  }, [taskId, pollOnce, stopPolling]);

  useEffect(() => {
    if (!taskId) {
      setStatus('');
      setError('');
      setStalled(false);
      stopPolling();
      return;
    }

    startPolling();
    return stopPolling;
  }, [taskId, startPolling, stopPolling]);

  const handleRetry = async () => {
    if (!taskId) return;
    try {
      await retryAiTask(taskId);
      startPolling();
    } catch {
      setError('\u91cd\u8bd5\u4efb\u52a1\u521b\u5efa\u5931\u8d25');
    }
  };

  if (!taskId || !status) return null;

  const config = STATUS_CONFIG[status] || { color: 'default', text: status };

  return (
    <Space>
      <Tag color={config.color}>{config.text}</Tag>
      {polling && (
        <Text type="secondary" style={{ fontSize: 12 }}>
          {'\u4efb\u52a1\u5904\u7406\u4e2d\uff0c\u8bf7\u7a0d\u5019...'}
        </Text>
      )}
      {(status === 'failed' || stalled) && (
        <Button size="small" icon={<ReloadOutlined />} onClick={handleRetry}>
          {status === 'failed' ? '\u91cd\u8bd5' : '\u91cd\u65b0\u62c9\u8d77'}
        </Button>
      )}
      {error && <Text type="danger" style={{ fontSize: 12 }}>{error}</Text>}
    </Space>
  );
}
