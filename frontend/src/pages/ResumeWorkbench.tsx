import { useState } from 'react';
import { App, Button, Card, Col, Empty, Row, Space, Spin, Tag, Typography, Upload } from 'antd';
import { DeleteOutlined, EyeOutlined, FileTextOutlined, InboxOutlined, PaperClipOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { analyzeResume, deleteResume, uploadResume } from '../api/resumes';
import type { Resume } from '../types/resume';
import { CLASSIFICATION_MAP } from '../types/resume';
import MarkdownReport from '../components/MarkdownReport';
import ReadablePreview from '../components/ReadablePreview';
import ScoreTable from '../components/ScoreTable';
import SourcePreviewModal from '../components/SourcePreviewModal';
import TaskStatus from '../components/TaskStatus';
import WorkbenchShell from '../components/WorkbenchShell';
import { SectionHeader } from '../components/ProductShell';

const { Dragger } = Upload;
const { Text } = Typography;

function resumeFileUrl(fileAssetId: number | null) {
  return fileAssetId ? `/api/v1/files/${fileAssetId}` : '';
}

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

export default function ResumeWorkbench() {
  const { message, modal } = App.useApp();
  const [currentTaskId, setCurrentTaskId] = useState<number | null>(null);
  const [analyzingResumeId, setAnalyzingResumeId] = useState<number | null>(null);
  const [uploading, setUploading] = useState(false);
  const [previewResume, setPreviewResume] = useState<Resume | null>(null);

  return (
    <WorkbenchShell
      pageKey="resumes"
      eyebrow="Resume Studio"
      title="简历工作台"
      description="把上传、原文预览和 AI 分析拆开布置，让每一份简历都像一份可阅读的评估档案。"
    >
      {({ refreshData, resumes, selectedCandidate, selectedCandidateId }) => {
        const orderedResumes = sortByCreatedAt(resumes);
        const latestResume = orderedResumes[0];

        const handleUploadResume = async (file: File) => {
          if (!selectedCandidateId) {
            message.warning('请先选择候选人');
            return false;
          }

          setUploading(true);
          try {
            await uploadResume(selectedCandidateId, file);
            message.success(`已上传简历 ${file.name}`);
            await refreshData();
            return true;
          } catch {
            message.error('上传简历失败');
            return false;
          } finally {
            setUploading(false);
          }
        };

        const handleAnalyzeResume = async (resumeId: number) => {
          if (!selectedCandidateId) return;
          setAnalyzingResumeId(resumeId);
          try {
            const result = await analyzeResume(selectedCandidateId, resumeId);
            setCurrentTaskId(result.task_id);
            message.success('已创建简历分析任务');
          } catch (error: any) {
            setAnalyzingResumeId(null);
            message.error(error?.response?.data?.detail || error?.message || '创建分析任务失败');
          }
        };

        const handleDeleteResume = (resume: Resume) => {
          if (!selectedCandidateId) return;
          modal.confirm({
            title: '删除这份简历？',
            content: '删除后会同时移除这份简历的原文与分析结果，适合处理上传错误。',
            okText: '删除',
            okType: 'danger',
            cancelText: '取消',
            onOk: async () => {
              try {
                await deleteResume(selectedCandidateId, resume.id);
                if (previewResume?.id === resume.id) {
                  setPreviewResume(null);
                }
                if (analyzingResumeId === resume.id) {
                  setAnalyzingResumeId(null);
                  setCurrentTaskId(null);
                }
                message.success('已删除简历记录');
                await refreshData();
              } catch {
                message.error('删除简历失败');
              }
            },
          });
        };

        return (
          <>
            <Row gutter={[18, 18]} className="workspace-layout">
              <Col xs={24} xl={9}>
                <div className="workspace-stack">
                  <Card size="small" className="upload-panel upload-panel--hero">
                    <SectionHeader
                      title="上传简历"
                      description={selectedCandidate ? `为 ${selectedCandidate.name} 添加新的简历版本，支持 PDF / DOC / DOCX / TXT。` : '支持 PDF / DOC / DOCX / TXT'}
                      actions={<PaperClipOutlined style={{ fontSize: 18, color: 'var(--color-primary)' }} />}
                    />
                    <Dragger
                      name="file"
                      accept=".pdf,.doc,.docx,.txt"
                      showUploadList={false}
                      customRequest={({ file }) => {
                        void handleUploadResume(file as File);
                        return { abort: () => {} };
                      }}
                      disabled={uploading}
                    >
                      {uploading ? (
                        <Spin>
                          <div style={{ padding: 46, textAlign: 'center' }}>简历上传中...</div>
                        </Spin>
                      ) : (
                        <>
                          <p className="ant-upload-drag-icon">
                            <InboxOutlined />
                          </p>
                          <p className="ant-upload-text">拖拽文件到这里，或点击选择简历</p>
                          <p className="ant-upload-hint">上传后可立即发起 AI 筛选，也支持保留多份版本对比。</p>
                        </>
                      )}
                    </Dragger>
                  </Card>

                  <Card size="small" className="source-preview-card workspace-sticky">
                    <SectionHeader
                      title="原始简历预览"
                      description={latestResume ? '默认展示最新上传版本，阅读区域更适合快速浏览。' : '上传后会在这里展示最新简历。'}
                      actions={latestResume ? (
                        <Button size="small" icon={<EyeOutlined />} onClick={() => setPreviewResume(latestResume)}>
                          放大查看
                        </Button>
                      ) : undefined}
                    />
                    {!latestResume ? (
                      <Empty description="暂无简历内容" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                    ) : latestResume.file_asset_id ? (
                      <div className="source-preview-inline-frame">
                        <iframe title={`resume-preview-${latestResume.id}`} src={resumeFileUrl(latestResume.file_asset_id)} />
                      </div>
                    ) : (
                      <ReadablePreview
                        title="提取文本"
                        content={latestResume.raw_text}
                        emptyText="暂无提取文本"
                        height={420}
                      />
                    )}
                  </Card>
                </div>
              </Col>

              <Col xs={24} xl={15}>
                <Card size="small" className="report-list-card">
                  <SectionHeader
                    title="简历分析报告"
                    description="每一份简历都保留原文查看入口，方便在报告和原始材料之间来回比对。"
                    actions={<Tag color="blue">{orderedResumes.length}</Tag>}
                  />

                  {orderedResumes.length === 0 ? (
                    <Empty description="还没有上传简历，先从左侧添加第一份材料" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                  ) : (
                    orderedResumes.map((resume) => {
                      const scores = parseScores(resume.ai_result_json);
                      const previewSubtitle = selectedCandidate
                        ? `${selectedCandidate.name} · 上传于 ${new Date(resume.created_at).toLocaleString('zh-CN')}`
                        : undefined;

                      return (
                        <div key={resume.id} className="record-surface record-surface--spacious">
                          <div className="record-surface__header">
                            <div className="record-surface__meta">
                              <Space wrap>
                                <FileTextOutlined />
                                <Text strong>简历 #{resume.id}</Text>
                                {resume.classification && (
                                  <Tag color={CLASSIFICATION_MAP[resume.classification]?.color}>
                                    {CLASSIFICATION_MAP[resume.classification]?.label || resume.classification}
                                  </Tag>
                                )}
                                {resume.total_score != null && (
                                  <Text
                                    style={{
                                      fontWeight: 700,
                                      color: resume.total_score >= 80 ? 'var(--color-primary)' : resume.total_score >= 60 ? '#faad14' : '#ff4d4f',
                                    }}
                                  >
                                    {resume.total_score} 分
                                  </Text>
                                )}
                              </Space>
                              <Text type="secondary" style={{ fontSize: 12 }}>
                                {new Date(resume.created_at).toLocaleString('zh-CN')}
                              </Text>
                            </div>

                            <Space wrap className="record-surface__actions">
                              <Button
                                icon={<EyeOutlined />}
                                onClick={() => setPreviewResume(resume)}
                              >
                                查看原简历
                              </Button>
                              <Button
                                danger
                                icon={<DeleteOutlined />}
                                onClick={() => handleDeleteResume(resume)}
                              >
                                删除
                              </Button>
                              {!resume.ai_report_markdown && (
                                <Button
                                  type="primary"
                                  icon={<ThunderboltOutlined />}
                                  loading={analyzingResumeId === resume.id}
                                  onClick={() => void handleAnalyzeResume(resume.id)}
                                >
                                  AI 筛选
                                </Button>
                              )}
                            </Space>
                          </div>

                          {currentTaskId && analyzingResumeId === resume.id && (
                            <div style={{ marginBottom: 12 }}>
                              <TaskStatus
                                taskId={currentTaskId}
                                onComplete={() => {
                                  void refreshData();
                                  setCurrentTaskId(null);
                                  setAnalyzingResumeId(null);
                                }}
                                onError={() => {
                                  setAnalyzingResumeId(null);
                                  setCurrentTaskId(null);
                                }}
                              />
                            </div>
                          )}

                          {resume.ai_report_markdown ? (
                            <Row gutter={[16, 16]} className="report-split-row">
                              <Col xs={24} xl={scores.length > 0 ? 16 : 24}>
                                <MarkdownReport content={resume.ai_report_markdown} title="AI 简历分析报告" />
                              </Col>
                              {scores.length > 0 && (
                                <Col xs={24} xl={8} className="insight-rail">
                                  <ScoreTable scores={scores} totalScore={resume.total_score} />
                                </Col>
                              )}
                            </Row>
                          ) : (
                            <ReadablePreview
                              title="简历文本预览"
                              content={resume.raw_text}
                              emptyText="这份简历暂时还没有可展示的文本内容"
                              height={240}
                            />
                          )}

                          <SourcePreviewModal
                            open={previewResume?.id === resume.id}
                            title={`简历原文 · #${resume.id}`}
                            subtitle={previewSubtitle}
                            iframeSrc={resume.file_asset_id ? resumeFileUrl(resume.file_asset_id) : undefined}
                            textContent={!resume.file_asset_id ? resume.raw_text : undefined}
                            onClose={() => setPreviewResume(null)}
                          />
                        </div>
                      );
                    })
                  )}
                </Card>
              </Col>
            </Row>
          </>
        );
      }}
    </WorkbenchShell>
  );
}
