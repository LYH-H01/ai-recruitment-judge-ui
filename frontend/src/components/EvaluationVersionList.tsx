import { useState } from 'react';
import { Card, Timeline, Typography, Empty, Select, Space, Tag } from 'antd';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import type { EvaluationVersion } from '../types/evaluation';
import MarkdownReport from './MarkdownReport';

const { Title, Text } = Typography;

interface Props {
  versions: EvaluationVersion[];
  loading?: boolean;
}

const SOURCE_LABELS: Record<string, { label: string; color: string }> = {
  ai: { label: 'AI生成', color: 'blue' },
  human: { label: '人工', color: 'green' },
  ai_after_revision: { label: 'AI修正', color: 'orange' },
};

export default function EvaluationVersionList({ versions, loading }: Props) {
  const [selectedVersion, setSelectedVersion] = useState<number | null>(null);

  if (!versions || versions.length === 0) {
    return (
      <Card size="small" title="历史版本">
        <Empty description="暂无版本记录" />
      </Card>
    );
  }

  const currentVersion = selectedVersion
    ? versions.find((v) => v.version_no === selectedVersion)
    : versions[0];

  return (
    <Card size="small" title="历史版本" loading={loading}>
      <Space style={{ marginBottom: 16 }}>
        <Text type="secondary" style={{ fontSize: 13 }}>选择版本：</Text>
        <Select
          value={selectedVersion || versions[0]?.version_no}
          onChange={setSelectedVersion}
          style={{ width: 200 }}
          options={versions.map((v) => ({
            value: v.version_no,
            label: `v${v.version_no} - ${new Date(v.created_at).toLocaleDateString('zh-CN')}`,
          }))}
        />
      </Space>

      {currentVersion && (
        <div>
          <Space style={{ marginBottom: 12 }}>
            <Tag color={SOURCE_LABELS[currentVersion.source]?.color || 'default'}>
              {SOURCE_LABELS[currentVersion.source]?.label || currentVersion.source}
            </Tag>
            <Text type="secondary" style={{ fontSize: 12 }}>
              {new Date(currentVersion.created_at).toLocaleString('zh-CN')}
            </Text>
          </Space>
          {currentVersion.change_reason && (
            <div style={{ marginBottom: 12, padding: '8px 12px', background: '#fff7e6', borderRadius: 6, fontSize: 13 }}>
              <Text type="secondary">修改原因：</Text>
              <Text>{currentVersion.change_reason}</Text>
            </div>
          )}
          <MarkdownReport content={currentVersion.report_markdown} />
        </div>
      )}
    </Card>
  );
}
