import type { ReactNode } from 'react';
import { Typography } from 'antd';

const { Title, Text } = Typography;

interface PageIntroProps {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
  meta?: ReactNode;
}

interface MetricCardProps {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
}

interface SectionHeaderProps {
  title: string;
  description?: string;
  actions?: ReactNode;
}

export function PageIntro({ eyebrow, title, description, actions, meta }: PageIntroProps) {
  return (
    <section className="product-page-intro">
      <div>
        {eyebrow && <Text className="product-eyebrow">{eyebrow}</Text>}
        <Title level={3} className="product-page-title">{title}</Title>
        {description && <Text className="product-page-description">{description}</Text>}
        {meta && <div className="product-page-meta">{meta}</div>}
      </div>
      {actions && <div className="product-page-actions">{actions}</div>}
    </section>
  );
}

export function MetricCard({ label, value, hint }: MetricCardProps) {
  return (
    <div className="metric-card">
      <Text className="metric-card__label">{label}</Text>
      <div className="metric-card__value">{value}</div>
      {hint && <div className="metric-card__hint">{hint}</div>}
    </div>
  );
}

export function SectionHeader({ title, description, actions }: SectionHeaderProps) {
  return (
    <div className="section-header">
      <div>
        <Title level={5} className="section-header__title">{title}</Title>
        {description && <Text className="section-header__description">{description}</Text>}
      </div>
      {actions && <div className="section-header__actions">{actions}</div>}
    </div>
  );
}

export function Surface({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`product-surface ${className}`.trim()}>{children}</section>;
}
