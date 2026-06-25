import { useMemo, useState } from 'react';
import { App, Button, Card, Col, Empty, Input, Row, Select, Space, Tag, Typography, Upload } from 'antd';
import { DeleteOutlined, EyeOutlined, FileAddOutlined, FileSearchOutlined, PlusOutlined, SendOutlined, ThunderboltOutlined } from '@ant-design/icons';
import mammoth from 'mammoth';
import { createInterview, deleteInterview, evaluateInterview } from '../api/interviews';
import type { Interview, InterviewCreate } from '../types/interview';
import { ROUND_TYPES } from '../types/interview';
import MarkdownReport from '../components/MarkdownReport';
import ReadablePreview from '../components/ReadablePreview';
import ScoreTable from '../components/ScoreTable';
import SourcePreviewModal from '../components/SourcePreviewModal';
import TaskStatus from '../components/TaskStatus';
import WorkbenchShell from '../components/WorkbenchShell';
import { SectionHeader } from '../components/ProductShell';

const { Text, Paragraph } = Typography;
const { TextArea } = Input;
const { Dragger } = Upload;

function parseScores(resultJson: string) {
  try {
    const data = JSON.parse(resultJson);
    return data.scores || [];
  } catch {
    return [];
  }
}

function sortByCreatedAt<T extends { created_at: string }>(items: T[]) {
  return [...items].sort((left, right) => new Date(right.created_at).getTime() - new Date(left.created_at).getTime());
}

export default function InterviewWorkbench() {
  const { message, modal } = App.useApp();
  const [currentTaskId, setCurrentTaskId] = useState<number | null>(null);
  const [evaluatingInterviewId, setEvaluatingInterviewId] = useState<number | null>(null);
  const [interviewFileReading, setInterviewFileReading] = useState(false);
  const [previewInterview, setPreviewInterview] = useState<Interview | null>(null);
  const [submittingInterview, setSubmittingInterview] = useState(false);
  const [interviewForm, setInterviewForm] = useState<InterviewCreate>({
    round_type: 'first',
    transcript_text: '',
  });

  const draftWordCount = useMemo(
    () => interviewForm.transcript_text.trim().split(/\s+/).filter(Boolean).length,
    [interviewForm.transcript_text],
  );

  return (
    <WorkbenchShell
      pageKey="interviews"
      eyebrow="Interview Studio"
      title="面试工作台"
      description="把面试录入、文本预览和 AI 报告拆成更自然的阅读流，整理长文本会舒服很多。"
    >
      {({ interviews, refreshData, selectedCandidate, selectedCandidateId }) => {
        const orderedInterviews = sortByCreatedAt(interviews);

        const handleInterviewFileUpload = async (file: File) => {
          try {
            setInterviewFileReading(true);
            const lowerName = file.name.toLowerCase();

            if (lowerName.endsWith('.docx')) {
              const arrayBuffer = await file.arrayBuffer();
              const result = await mammoth.extractRawText({ arrayBuffer });
              const text = result.value.trim();
              if (!text) {
                message.warning('没有从 docx 中提取到文本，请尝试复制粘贴');
                return;
              }
              setInterviewForm((current) => ({ ...current, transcript_text: text }));
              message.success(`已读取 ${file.name}`);
              return;
            }

            if (lowerName.endsWith('.md') || lowerName.endsWith('.txt')) {
              const text = await file.text();
              if (!text.trim()) {
                message.warning('文件内容为空');
                return;
              }
              setInterviewForm((current) => ({ ...current, transcript_text: text }));
              message.success(`已读取 ${file.name}`);
              return;
            }

            message.warning('请上传 txt、md 或 docx 文件');
          } catch {
            message.error(`读取文件 ${file.name} 失败`);
          } finally {
            setInterviewFileReading(false);
          }
        };

        const handleCreateInterview = async () => {
          if (!selectedCandidateId) return;
          if (!interviewForm.transcript_text.trim()) {
            message.warning('请先输入面试文本');
            return;
          }

          setSubmittingInterview(true);
          try {
            await createInterview(selectedCandidateId, interviewForm);
            message.success('面试记录已创建');
            setInterviewForm({ round_type: 'first', transcript_text: '' });
            await refreshData();
          } catch {
            message.error('创建面试记录失败');
          } finally {
            setSubmittingInterview(false);
          }
        };

        const handleEvaluateInterview = async (interviewId: number) => {
          if (!selectedCandidateId) return;
          setEvaluatingInterviewId(interviewId);
          try {
            const result = await evaluateInterview(selectedCandidateId, interviewId);
            setCurrentTaskId(result.task_id);
            message.success('已创建面试评估任务');
          } catch {
            setEvaluatingInterviewId(null);
            message.error('创建面试评估任务失败');
          }
        };

        const handleDeleteInterview = (interview: Interview) => {
          if (!selectedCandidateId) return;
          modal.confirm({
            title: '删除这条面试记录？',
            content: '删除后会同时移除原始面试文本和 AI 评估结果，适合处理误上传或错误录入。',
            okText: '删除',
            okType: 'danger',
            cancelText: '取消',
            onOk: async () => {
              try {
                await deleteInterview(selectedCandidateId, interview.id);
                if (previewInterview?.id === interview.id) {
                  setPreviewInterview(null);
                }
                if (evaluatingInterviewId === interview.id) {
                  setEvaluatingInterviewId(null);
                  setCurrentTaskId(null);
                }
                message.success('已删除面试记录');
                await refreshData();
              } catch {
                message.error('删除面试记录失败');
              }
            },
          });
        };

        return (
          <Row gutter={[18, 18]} className="workspace-layout">
            <Col xs={24} xl={10}>
              <div className="workspace-stack">
                <Card size="small" className="upload-panel upload-panel--hero">
                  <SectionHeader
                    title="录入面试文本"
                    description={selectedCandidate ? `为 ${selectedCandidate.name} 整理面试纪要，支持文本粘贴或文件导入。` : '支持文本粘贴或文件导入'}
                    actions={<PlusOutlined style={{ fontSize: 18, color: 'var(--color-primary)' }} />}
                  />

                  <Dragger
                    name="interview-file"
                    accept=".txt,.md,.docx"
                    showUploadList={false}
                    customRequest={({ file }) => {
                      void handleInterviewFileUpload(file as File);
                      return { abort: () => {} };
                    }}
                    disabled={interviewFileReading}
                    style={{ marginBottom: 14 }}
                  >
                    <p className="ant-upload-drag-icon">
                      <FileAddOutlined style={{ color: 'var(--color-primary)' }} />
                    </p>
                    <p className="ant-upload-text">
                      {interviewFileReading ? '正在读取文件...' : '拖拽或点击导入面试文本'}
                    </p>
                    <p className="ant-upload-hint">支持 .txt / .md / .docx，导入后仍可继续编辑。</p>
                  </Dragger>

                  <Space direction="vertical" style={{ width: '100%' }} size={12}>
                    <Row gutter={12}>
                      <Col span={12}>
                        <Select
                          value={interviewForm.round_type}
                          onChange={(value) => setInterviewForm((current) => ({ ...current, round_type: value }))}
                          options={ROUND_TYPES.map((round) => ({ label: round.label, value: round.value }))}
                          style={{ width: '100%' }}
                          placeholder="选择面试轮次"
                        />
                      </Col>
                      <Col span={12}>
                        <Input
                          placeholder="面试官（选填）"
                          value={interviewForm.interviewer}
                          onChange={(event) => setInterviewForm((current) => ({ ...current, interviewer: event.target.value }))}
                        />
                      </Col>
                    </Row>

                    <TextArea
                      rows={12}
                      placeholder="在这里粘贴或整理面试文本..."
                      value={interviewForm.transcript_text}
                      onChange={(event) => setInterviewForm((current) => ({ ...current, transcript_text: event.target.value }))}
                    />

                    <div className="draft-meta-row">
                      <Text type="secondary">当前草稿约 {draftWordCount} 个词</Text>
                      <Space>
                        <Button onClick={() => setInterviewForm({ round_type: 'first', transcript_text: '' })}>
                          清空
                        </Button>
                        <Button
                          type="primary"
                          icon={<SendOutlined />}
                          loading={submittingInterview}
                          onClick={() => void handleCreateInterview()}
                        >
                          提交并进入评估
                        </Button>
                      </Space>
                    </div>
                  </Space>
                </Card>

                <Card size="small" className="source-preview-card workspace-sticky">
                  <SectionHeader
                    title="面试文本预览"
                    description="录入中的文本会在这里以更舒服的阅读格式展示。"
                    actions={<FileSearchOutlined style={{ color: 'var(--color-primary)' }} />}
                  />
                  {interviewForm.transcript_text.trim() ? (
                    <ReadablePreview title="当前草稿" content={interviewForm.transcript_text} height={420} />
                  ) : (
                    <Empty description="导入或输入文本后，会在这里实时预览" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                  )}
                </Card>
              </div>
            </Col>

            <Col xs={24} xl={14}>
              <Card size="small" className="report-list-card">
                <SectionHeader
                  title="面试分析报告"
                  description="每一份 AI 评估都保留原始面试文本入口，方便在结论和原始表达之间来回核对。"
                  actions={<Tag color="blue">{orderedInterviews.length}</Tag>}
                />

                {orderedInterviews.length === 0 ? (
                  <Empty description="还没有面试记录，先从左侧录入第一份文本" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                ) : (
                  orderedInterviews.map((interview) => {
                    const scores = parseScores(interview.ai_result_json);
                    return (
                      <div key={interview.id} className="record-surface record-surface--spacious">
                        <div className="record-surface__header">
                          <div className="record-surface__meta">
                            <Space wrap>
                              <Text strong>{interview.round_name}</Text>
                              <Tag>{interview.round_type}</Tag>
                              {interview.interviewer && <Text type="secondary">面试官 · {interview.interviewer}</Text>}
                              {interview.total_score != null && (
                                <Text
                                  style={{
                                    fontWeight: 700,
                                    color: interview.total_score >= 80 ? 'var(--color-primary)' : interview.total_score >= 60 ? '#faad14' : '#ff4d4f',
                                  }}
                                >
                                  {interview.total_score} 分
                                </Text>
                              )}
                            </Space>
                            <Text type="secondary" style={{ fontSize: 12 }}>
                              {new Date(interview.created_at).toLocaleString('zh-CN')}
                            </Text>
                          </div>

                          <Space wrap className="record-surface__actions">
                            <Button icon={<EyeOutlined />} onClick={() => setPreviewInterview(interview)}>
                              查看原文本
                            </Button>
                            <Button
                              danger
                              icon={<DeleteOutlined />}
                              onClick={() => handleDeleteInterview(interview)}
                            >
                              删除
                            </Button>
                            {!interview.ai_report_markdown && (
                              <Button
                                type="primary"
                                icon={<ThunderboltOutlined />}
                                loading={evaluatingInterviewId === interview.id}
                                onClick={() => void handleEvaluateInterview(interview.id)}
                              >
                                AI 评估
                              </Button>
                            )}
                          </Space>
                        </div>

                        {currentTaskId && evaluatingInterviewId === interview.id && (
                          <div style={{ marginBottom: 12 }}>
                            <TaskStatus
                              taskId={currentTaskId}
                              onComplete={() => {
                                void refreshData();
                                setCurrentTaskId(null);
                                setEvaluatingInterviewId(null);
                              }}
                              onError={() => {
                                setCurrentTaskId(null);
                                setEvaluatingInterviewId(null);
                              }}
                            />
                          </div>
                        )}

                        {interview.ai_report_markdown ? (
                          <Row gutter={[16, 16]} className="report-split-row">
                            <Col xs={24} xl={scores.length > 0 ? 16 : 24}>
                              <MarkdownReport content={interview.ai_report_markdown} title={`${interview.round_name} AI 评估报告`} />
                            </Col>
                            {scores.length > 0 && (
                              <Col xs={24} xl={8} className="insight-rail">
                                <ScoreTable scores={scores} totalScore={interview.total_score} title="面试评分" />
                              </Col>
                            )}
                          </Row>
                        ) : (
                          <ReadablePreview
                            title="原始面试文本"
                            content={interview.transcript_text}
                            emptyText="暂无面试文本"
                            height={240}
                          />
                        )}
                      </div>
                    );
                  })
                )}
              </Card>
            </Col>

            <SourcePreviewModal
              open={Boolean(previewInterview)}
              title={previewInterview ? `${previewInterview.round_name} · 原始面试文本` : '原始面试文本'}
              subtitle={previewInterview ? `${selectedCandidate?.name || ''} · ${new Date(previewInterview.created_at).toLocaleString('zh-CN')}` : undefined}
              textContent={previewInterview?.transcript_text}
              onClose={() => setPreviewInterview(null)}
            />
          </Row>
        );
      }}
    </WorkbenchShell>
  );
}
