import { useEffect, useState } from 'react';
import { Button, Drawer, Empty, Spin, Space, Tag, Typography } from 'antd';
import {
  ArrowRightOutlined,
  FileTextOutlined,
  ExperimentOutlined,
  UserOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import type { Candidate } from '../types/candidate';
import type { Resume } from '../types/resume';
import type { Interview } from '../types/interview';
import { getResumes } from '../api/resumes';
import { getInterviews } from '../api/interviews';
import MarkdownReport from './MarkdownReport';
import ReadablePreview from './ReadablePreview';
import ScoreTable from './ScoreTable';

const { Text, Title } = Typography;

interface Props {
  candidate: Candidate | null;
  open: boolean;
  onClose: () => void;
}

function parseScores(resultJson: string) {
  try {
    const data = JSON.parse(resultJson);
    return Array.isArray(data.scores) ? data.scores : [];
  } catch {
    return [];
  }
}

export default function CandidatePreviewDrawer({ candidate, open, onClose }: Props) {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [interviews, setInterviews] = useState<Interview[]>([]);

  useEffect(() => {
    if (!open || !candidate) return;

    setLoading(true);
    Promise.all([getResumes(candidate.id), getInterviews(candidate.id)])
      .then(([resumeList, interviewList]) => {
        setResumes(resumeList);
        setInterviews(interviewList);
      })
      .finally(() => setLoading(false));
  }, [candidate, open]);

  const latestResume = resumes[0];
  const latestInterview = interviews[0];
  const report = latestResume?.ai_report_markdown || latestInterview?.ai_report_markdown || '';
  const scores = parseScores(latestResume?.ai_result_json || latestInterview?.ai_result_json || '');

  return (
    <Drawer
      title={null}
      open={open}
      onClose={onClose}
      width={560}
      className="preview-drawer"
      styles={{ body: { padding: 0 } }}
    >
      {!candidate ? null : (
        <div className="candidate-preview">
          <header className="candidate-preview__hero">
            <div className="candidate-preview__avatar">
              <UserOutlined />
            </div>
            <div>
              <Title level={4} style={{ margin: 0 }}>{candidate.name}</Title>
              <Text type="secondary">
                {candidate.target_position || candidate.position_type || '未设置岗位'}
                {candidate.current_company ? ` · ${candidate.current_company}` : ''}
              </Text>
              <div style={{ marginTop: 10 }}>
                <Space size={8} wrap>
                  {candidate.status && <Tag color="blue">{candidate.status}</Tag>}
                  {candidate.classification && <Tag color="green">{candidate.classification}</Tag>}
                  {candidate.total_score != null && <Tag color="geekblue">综合评分 {candidate.total_score}</Tag>}
                </Space>
              </div>
            </div>
          </header>

          {loading ? (
            <div className="candidate-preview__loading"><Spin /></div>
          ) : (
            <div className="candidate-preview__content">
              <section className="candidate-preview__section">
                <div className="candidate-preview__section-title">
                  <FileTextOutlined />
                  <span>简历摘要</span>
                </div>
                {latestResume ? (
                  <ReadablePreview
                    title="原始简历摘要"
                    content={latestResume.raw_text}
                    height={190}
                    emptyText="暂无简历内容"
                  />
                ) : (
                  <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无简历" />
                )}
              </section>

              <section className="candidate-preview__section">
                <div className="candidate-preview__section-title">
                  <ExperimentOutlined />
                  <span>面试文本</span>
                </div>
                {latestInterview ? (
                  <ReadablePreview
                    title={latestInterview.round_name || '最近一轮面试'}
                    content={latestInterview.transcript_text}
                    height={150}
                    emptyText="暂无面试文本"
                  />
                ) : (
                  <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无面试记录" />
                )}
              </section>

              {report && (
                <section className="candidate-preview__section">
                  <MarkdownReport content={report} title="分析报告" height={260} />
                </section>
              )}

              {scores.length > 0 && (
                <section className="candidate-preview__section">
                  <ScoreTable scores={scores} totalScore={candidate.total_score} title="能力评分" />
                </section>
              )}
            </div>
          )}

          <footer className="candidate-preview__footer">
            <Button onClick={onClose}>关闭</Button>
            <Button
              type="primary"
              icon={<ArrowRightOutlined />}
              onClick={() => navigate(`/candidates/${candidate.id}`)}
            >
              进入详情页
            </Button>
          </footer>
        </div>
      )}
    </Drawer>
  );
}
