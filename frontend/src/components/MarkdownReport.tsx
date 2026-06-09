import { Card, Typography, Empty } from 'antd';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const { Title } = Typography;

interface Props {
  content: string;
  title?: string;
  height?: number | string;
}

export default function MarkdownReport({ content, title = 'AI报告', height }: Props) {
  if (!content) {
    return (
      <Card size="small">
        <Empty description="暂无报告" />
      </Card>
    );
  }

  return (
    <Card
      size="small"
      title={<span style={{ fontSize: 14, fontWeight: 600 }}>{title}</span>}
      style={{ marginBottom: 16 }}
      styles={{ body: { padding: '12px 16px', ...(height ? { maxHeight: height, overflow: 'auto' } : {}) } }}
    >
      <div className="report-markdown">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>
          {content}
        </ReactMarkdown>
      </div>
    </Card>
  );
}
