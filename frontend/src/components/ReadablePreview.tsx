interface Props {
  title: string;
  content?: string | null;
  emptyText?: string;
  height?: number | string;
}

export default function ReadablePreview({
  title,
  content,
  emptyText = '暂无文本内容',
  height = 220,
}: Props) {
  return (
    <section className="reading-preview">
      <div className="reading-preview__header">
        <span>{title}</span>
      </div>
      <div className="reading-preview__body" style={{ maxHeight: height }}>
        {content?.trim() || emptyText}
      </div>
    </section>
  );
}
