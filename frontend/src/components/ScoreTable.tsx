import { Card, Typography, Empty } from 'antd';

const { Text, Title } = Typography;

interface ScoreItem {
  name: string;
  score: number;
  max_score?: number;
}

interface Props {
  scores: ScoreItem[];
  totalScore?: number | null;
  title?: string;
}

export default function ScoreTable({ scores, totalScore, title = '评分维度' }: Props) {
  if (!scores || scores.length === 0) {
    return null;
  }

  return (
    <Card size="small" style={{ marginBottom: 16 }}>
      <Title level={5} style={{ marginBottom: 12, fontSize: 14 }}>{title}</Title>
      {totalScore !== null && totalScore !== undefined && (
        <div style={{
          textAlign: 'center',
          padding: '12px 0 16px',
          marginBottom: 12,
          borderBottom: '1px solid var(--color-border)',
        }}>
          <Text type="secondary" style={{ fontSize: 12, display: 'block' }}>综合评分</Text>
          <Text style={{
            fontSize: 36,
            fontWeight: 700,
            color: totalScore >= 80 ? '#52c41a' : totalScore >= 60 ? '#faad14' : '#ff4d4f',
            lineHeight: 1.2,
          }}>
            {totalScore}
          </Text>
        </div>
      )}
      {scores.map((item, idx) => (
        <div className="score-bar" key={idx}>
          <span className="score-label">{item.name}</span>
          <div className="score-track">
            <div
              className="score-fill"
              style={{
                width: `${Math.min(100, (item.score / (item.max_score || 100)) * 100)}%`,
                background: item.score >= 80
                  ? 'linear-gradient(90deg, #52c41a, #73d13d)'
                  : item.score >= 60
                    ? 'linear-gradient(90deg, #faad14, #f0b429)'
                    : 'linear-gradient(90deg, #ff4d4f, #ff7875)',
              }}
            />
          </div>
          <span className="score-value">{item.score}</span>
        </div>
      ))}
    </Card>
  );
}
