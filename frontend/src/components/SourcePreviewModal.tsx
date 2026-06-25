import { Modal, Typography } from 'antd';

const { Text } = Typography;

interface SourcePreviewModalProps {
  open: boolean;
  title: string;
  subtitle?: string;
  textContent?: string | null;
  iframeSrc?: string;
  onClose: () => void;
}

export default function SourcePreviewModal({
  open,
  title,
  subtitle,
  textContent,
  iframeSrc,
  onClose,
}: SourcePreviewModalProps) {
  return (
    <Modal
      open={open}
      title={title}
      onCancel={onClose}
      footer={null}
      width={iframeSrc ? 980 : 860}
      destroyOnHidden
    >
      {subtitle && (
        <Text type="secondary" style={{ display: 'block', marginBottom: 14 }}>
          {subtitle}
        </Text>
      )}

      {iframeSrc ? (
        <div className="source-preview-modal__frame">
          <iframe title={title} src={iframeSrc} />
        </div>
      ) : (
        <div className="source-preview-modal__text">
          {textContent?.trim() || '暂无可预览内容'}
        </div>
      )}
    </Modal>
  );
}
