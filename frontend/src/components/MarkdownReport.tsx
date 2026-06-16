import { Empty } from 'antd';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface Props {
  content: string;
  title?: string;
  height?: number | string;
}

export default function MarkdownReport({ content, title = 'AI报告', height }: Props) {
  if (!content) {
    return (
      <div className="report-reader report-reader--empty">
        <Empty description="暂无报告" />
      </div>
    );
  }

  return (
    <section className="report-reader">
      <div className="report-reader__header">
        <span>{title}</span>
        <span>AI 生成</span>
      </div>
      <div
        className="report-reader__body report-markdown"
        style={height ? { maxHeight: height, overflow: 'auto' } : undefined}
      >
        <ReactMarkdown remarkPlugins={[remarkGfm]}>
          {content}
        </ReactMarkdown>
      </div>
    </section>
  );
}
