import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { App, Button, Card, Empty, Space, Spin, Tag, Typography } from 'antd';
import { ArrowLeftOutlined, FileTextOutlined, SolutionOutlined } from '@ant-design/icons';
import { useNavigate, useParams } from 'react-router-dom';
import { getCandidate } from '../api/candidates';
import { getInterviews } from '../api/interviews';
import { getResumes } from '../api/resumes';
import type { Candidate } from '../types/candidate';
import type { Interview } from '../types/interview';
import type { Resume } from '../types/resume';
import { CANDIDATE_STATUSES } from '../types/candidate';
import { MetricCard, PageIntro, SectionHeader, Surface } from './ProductShell';

const { Text, Title } = Typography;

interface WorkbenchShellProps {
  eyebrow: string;
  title: string;
  description: string;
  pageKey: 'resumes' | 'interviews';
  children: (context: WorkbenchShellContext) => ReactNode;
}

export interface WorkbenchShellContext {
  interviews: Interview[];
  loadingData: boolean;
  resumes: Resume[];
  selectedCandidate: Candidate | null;
  selectedCandidateId: number | null;
  refreshData: () => Promise<void>;
}

function normalizeCandidateId(value?: string) {
  if (!value) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export default function WorkbenchShell({
  eyebrow,
  title,
  description,
  pageKey,
  children,
}: WorkbenchShellProps) {
  const { message } = App.useApp();
  const navigate = useNavigate();
  const { candidateId } = useParams<{ candidateId: string }>();

  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [loadingData, setLoadingData] = useState(false);

  const selectedCandidateId = useMemo(() => normalizeCandidateId(candidateId), [candidateId]);

  const refreshData = useCallback(async () => {
    if (!selectedCandidateId) {
      setSelectedCandidate(null);
      setResumes([]);
      setInterviews([]);
      return;
    }

    setLoadingData(true);
    try {
      const [candidateData, resumeData, interviewData] = await Promise.all([
        getCandidate(selectedCandidateId),
        getResumes(selectedCandidateId),
        getInterviews(selectedCandidateId),
      ]);
      setSelectedCandidate(candidateData);
      setResumes(resumeData);
      setInterviews(interviewData);
    } catch {
      message.error('获取候选人工作台数据失败');
      setSelectedCandidate(null);
    } finally {
      setLoadingData(false);
    }
  }, [message, selectedCandidateId]);

  useEffect(() => {
    void refreshData();
  }, [refreshData]);

  const resumeReportCount = resumes.filter((resume) => resume.ai_report_markdown).length;
  const interviewReportCount = interviews.filter((interview) => interview.ai_report_markdown).length;
  const selectedStatus = selectedCandidate ? CANDIDATE_STATUSES[selectedCandidate.status] : null;

  const workspaceNav = selectedCandidateId ? (
    <div className="workspace-switcher">
      <Button
        type={pageKey === 'resumes' ? 'primary' : 'default'}
        icon={<FileTextOutlined />}
        onClick={() => navigate(`/workspace/${selectedCandidateId}/resumes`)}
      >
        简历工作台
      </Button>
      <Button
        type={pageKey === 'interviews' ? 'primary' : 'default'}
        icon={<SolutionOutlined />}
        onClick={() => navigate(`/workspace/${selectedCandidateId}/interviews`)}
      >
        面试工作台
      </Button>
    </div>
  ) : null;

  return (
    <div>
      <PageIntro
        eyebrow={eyebrow}
        title={title}
        description={description}
        meta={workspaceNav}
        actions={(
          <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/workspace')}>
            返回候选人选择
          </Button>
        )}
      />

      {!selectedCandidateId ? (
        <Card>
          <Empty description="还没有选择候选人，请先回到工作台挑选一位候选人" />
        </Card>
      ) : (
        <>
          <Surface className="workbench-candidate-surface">
            <SectionHeader
              title="当前操作候选人"
              description="这里保留候选人的核心背景信息，工作流本身不再混入候选人列表。"
              actions={selectedStatus ? <Tag color={selectedStatus.color}>{selectedStatus.label}</Tag> : undefined}
            />

            {selectedCandidate ? (
              <div className="workbench-candidate-strip">
                <div className="workbench-candidate-strip__main">
                  <Title level={4} style={{ margin: 0 }}>
                    {selectedCandidate.name}
                  </Title>
                  <div className="workbench-candidate-strip__meta">
                    <span>{selectedCandidate.current_company || '未填写当前公司'}</span>
                    <span>·</span>
                    <span>{selectedCandidate.target_position || selectedCandidate.position_type || '未设置目标岗位'}</span>
                    {selectedCandidate.city && (
                      <>
                        <span>·</span>
                        <span>{selectedCandidate.city}</span>
                      </>
                    )}
                  </div>
                </div>

                <div className="workbench-candidate-strip__stats">
                  <span className="candidate-chip">简历 {resumes.length}</span>
                  <span className="candidate-chip">面试 {interviews.length}</span>
                  <span className="candidate-chip">报告 {resumeReportCount + interviewReportCount}</span>
                  {selectedCandidate.total_score != null && (
                    <span className="candidate-chip candidate-chip--score">{selectedCandidate.total_score} 分</span>
                  )}
                </div>
              </div>
            ) : (
              <Text type="secondary">正在加载候选人信息...</Text>
            )}
          </Surface>

          {selectedCandidate && (
            <div className="metric-grid">
              <MetricCard label="简历资料" value={resumes.length} hint={`${resumeReportCount} 份已生成报告`} />
              <MetricCard label="面试记录" value={interviews.length} hint={`${interviewReportCount} 份已生成报告`} />
              <MetricCard
                label="综合评分"
                value={selectedCandidate.total_score ?? '-'}
                hint={selectedCandidate.classification || '等待 AI 评估'}
              />
              <MetricCard
                label="当前候选人"
                value={<span style={{ fontSize: 22 }}>{selectedCandidate.name}</span>}
                hint={selectedCandidate.target_position || selectedCandidate.position_type || '尚未设置目标岗位'}
              />
            </div>
          )}

          <Spin spinning={loadingData}>
            {children({
              interviews,
              loadingData,
              resumes,
              selectedCandidate,
              selectedCandidateId,
              refreshData,
            })}
          </Spin>
        </>
      )}
    </div>
  );
}
