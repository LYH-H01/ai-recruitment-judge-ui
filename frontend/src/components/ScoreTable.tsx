import { Typography } from 'antd';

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
    <section className="score-panel">
      <Title level={5} style={{ marginBottom: 14, fontSize: 14 }}>{title}</Title>
      {totalScore !== null && totalScore !== undefined && (
        <div className="score-panel__total">
          <Text type="secondary" style={{ fontSize: 12, display: 'block' }}>综合评分</Text>
          <Text style={{
            fontSize: 38,
            fontWeight: 700,
            color: totalScore >= 80 ? 'var(--color-primary)' : totalScore >= 60 ? '#faad14' : '#ff4d4f',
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
                  ? 'linear-gradient(90deg, #2563eb, #60a5fa)'
                  : item.score >= 60
                    ? 'linear-gradient(90deg, #faad14, #f0b429)'
                    : 'linear-gradient(90deg, #ff4d4f, #ff7875)',
              }}
            />
          </div>
          <span className="score-value">{item.score}</span>
        </div>
      ))}
    </section>
  );
}
