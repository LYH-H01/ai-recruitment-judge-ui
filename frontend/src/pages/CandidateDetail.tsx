import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Button,
  Card,
  Col,
  Descriptions,
  Empty,
  Form,
  Input,
  Modal,
  Row,
  Select,
  Space,
  Spin,
  Tabs,
  Tag,
  Timeline,
  Typography,
  message,
} from 'antd';
import {
  AimOutlined,
  ArrowLeftOutlined,
  BankOutlined,
  DeleteOutlined,
  EditOutlined,
  ExperimentOutlined,
  EyeOutlined,
  FileTextOutlined,
  HistoryOutlined,
  PaperClipOutlined,
  UserOutlined,
} from '@ant-design/icons';
import { getCandidate, getCandidateTimeline, updateCandidate } from '../api/candidates';
import { deleteInterview, getInterviews } from '../api/interviews';
import { deleteResume, getResumes } from '../api/resumes';
import MarkdownReport from '../components/MarkdownReport';
import { MetricCard } from '../components/ProductShell';
import ReadablePreview from '../components/ReadablePreview';
import ScoreTable from '../components/ScoreTable';
import SourcePreviewModal from '../components/SourcePreviewModal';
import type { Candidate, CandidateUpdate, TimelineEvent } from '../types/candidate';
import { CANDIDATE_STATUSES, POSITION_TYPES } from '../types/candidate';
import type { Interview } from '../types/interview';
import type { Resume } from '../types/resume';
import { CLASSIFICATION_MAP } from '../types/resume';

const { Text, Title } = Typography;

type PreviewState =
  | {
      title: string;
      subtitle?: string;
      iframeSrc?: string;
      textContent?: string | null;
    }
  | null;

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

export default function CandidateDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [activeTab, setActiveTab] = useState('basic');
  const [previewState, setPreviewState] = useState<PreviewState>(null);

  const [editModalOpen, setEditModalOpen] = useState(false);
  const [editForm] = Form.useForm();
  const [updating, setUpdating] = useState(false);

  const fetchData = useCallback(async () => {
    if (!id) return;

    setLoading(true);
    try {
      const candidateId = Number(id);
      const [candidateData, timelineData, resumeData, interviewData] = await Promise.all([
        getCandidate(candidateId),
        getCandidateTimeline(candidateId),
        getResumes(candidateId),
        getInterviews(candidateId),
      ]);

      setCandidate(candidateData);
      setTimeline(timelineData.events);
      setResumes(resumeData);
      setInterviews(interviewData);
    } catch {
      message.error('获取候选人信息失败');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    void fetchData();
  }, [fetchData]);

  const handleEdit = async (values: CandidateUpdate) => {
    if (!id) return;

    setUpdating(true);
    try {
      await updateCandidate(Number(id), values);
      message.success('候选人信息已更新');
      setEditModalOpen(false);
      await fetchData();
    } catch {
      message.error('更新候选人失败');
    } finally {
      setUpdating(false);
    }
  };

  const handleArchiveCandidate = () => {
    if (!id || !candidate) return;

    Modal.confirm({
      title: '确认淘汰候选人',
      content: `确认将 ${candidate.name} 标记为已淘汰吗？相关简历和面试记录会继续保留。`,
      okText: '确认',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          await updateCandidate(Number(id), { status: 'rejected' } as CandidateUpdate);
          message.success('候选人状态已更新为已淘汰');
          await fetchData();
        } catch {
          message.error('操作失败');
        }
      },
    });
  };

  const openResumePreview = (resume: Resume) => {
    setPreviewState({
      title: `简历原文 · #${resume.id}`,
      subtitle: `${candidate?.name || ''} · 上传于 ${new Date(resume.created_at).toLocaleString('zh-CN')}`,
      iframeSrc: resume.file_asset_id ? resumeFileUrl(resume.file_asset_id) : undefined,
      textContent: !resume.file_asset_id ? resume.raw_text : undefined,
    });
  };

  const openInterviewPreview = (interview: Interview) => {
    setPreviewState({
      title: `${interview.round_name} · 原始面试文本`,
      subtitle: `${candidate?.name || ''} · ${new Date(interview.created_at).toLocaleString('zh-CN')}`,
      textContent: interview.transcript_text,
    });
  };

  const handleDeleteResume = (resume: Resume) => {
    if (!id) return;
    Modal.confirm({
      title: '删除这份简历？',
      content: '删除后会同时移除这份简历的原文和分析结果，适合处理上传错误。',
      okText: '删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          await deleteResume(Number(id), resume.id);
          if (previewState?.title.includes(`#${resume.id}`)) {
            setPreviewState(null);
          }
          message.success('已删除简历记录');
          await fetchData();
        } catch {
          message.error('删除简历失败');
        }
      },
    });
  };

  const handleDeleteInterview = (interview: Interview) => {
    if (!id) return;
    Modal.confirm({
      title: '删除这条面试记录？',
      content: '删除后会同时移除原始面试文本和 AI 评估结果，适合处理录入错误。',
      okText: '删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          await deleteInterview(Number(id), interview.id);
          if (previewState?.title.includes(interview.round_name)) {
            setPreviewState(null);
          }
          message.success('已删除面试记录');
          await fetchData();
        } catch {
          message.error('删除面试记录失败');
        }
      },
    });
  };

  const resumeReportCount = useMemo(
    () => resumes.filter((resume) => resume.ai_report_markdown).length,
    [resumes],
  );
  const interviewReportCount = useMemo(
    () => interviews.filter((interview) => interview.ai_report_markdown).length,
    [interviews],
  );

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 80 }}>
        <Spin size="large" />
      </div>
    );
  }

  if (!candidate) {
    return (
      <div style={{ textAlign: 'center', padding: 80 }}>
        <Empty description="未找到候选人" />
        <Button onClick={() => navigate('/candidates')} style={{ marginTop: 16 }}>
          返回列表
        </Button>
      </div>
    );
  }

  const statusConfig = CANDIDATE_STATUSES[candidate.status];

  const tabItems = [
    {
      key: 'basic',
      label: (
        <span>
          <UserOutlined /> 概览
        </span>
      ),
      children: (
        <div>
          <Row gutter={16} style={{ marginBottom: 16 }}>
            <Col span={12}>
              <Card size="small" className="soft-summary-card">
                <Space>
                  <FileTextOutlined style={{ fontSize: 20, color: 'var(--color-primary)' }} />
                  <div>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      简历报告
                    </Text>
                    <br />
                    {resumeReportCount > 0 ? (
                      <Text style={{ fontWeight: 600, color: 'var(--color-primary)' }}>
                        已生成 {resumeReportCount} 份报告
                      </Text>
                    ) : resumes.length > 0 ? (
                      <Text type="secondary">等待 AI 分析</Text>
                    ) : (
                      <Text type="secondary">尚未上传</Text>
                    )}
                  </div>
                </Space>
              </Card>
            </Col>
            <Col span={12}>
              <Card size="small" className="soft-summary-card">
                <Space>
                  <ExperimentOutlined style={{ fontSize: 20, color: 'var(--color-primary)' }} />
                  <div>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      面试报告
                    </Text>
                    <br />
                    {interviewReportCount > 0 ? (
                      <Text style={{ fontWeight: 600, color: 'var(--color-primary)' }}>
                        已生成 {interviewReportCount} 份报告
                      </Text>
                    ) : interviews.length > 0 ? (
                      <Text type="secondary">等待 AI 评估</Text>
                    ) : (
                      <Text type="secondary">暂无记录</Text>
                    )}
                  </div>
                </Space>
              </Card>
            </Col>
          </Row>

          <Row gutter={24}>
            <Col span={16}>
              <Card size="small" style={{ marginBottom: 16 }}>
                <Descriptions
                  column={2}
                  size="small"
                  bordered
                  styles={{
                    label: {
                      width: 100,
                      fontSize: 13,
                      fontWeight: 500,
                      color: 'var(--color-text-secondary)',
                      background: '#f4f8ff',
                    },
                    content: {
                      fontSize: 13,
                    },
                  }}
                >
                  <Descriptions.Item label="姓名">
                    <Text strong style={{ fontSize: 15 }}>
                      {candidate.name}
                    </Text>
                  </Descriptions.Item>
                  <Descriptions.Item label="性别">{candidate.gender || '-'}</Descriptions.Item>
                  <Descriptions.Item label="手机号">{candidate.phone || '-'}</Descriptions.Item>
                  <Descriptions.Item label="邮箱">{candidate.email || '-'}</Descriptions.Item>
                  <Descriptions.Item label="年龄">{candidate.age ?? '-'}</Descriptions.Item>
                  <Descriptions.Item label="城市">{candidate.city || '-'}</Descriptions.Item>
                  <Descriptions.Item label="当前公司">{candidate.current_company || '-'}</Descriptions.Item>
                  <Descriptions.Item label="目标岗位">{candidate.target_position || '-'}</Descriptions.Item>
                  <Descriptions.Item label="岗位类型">
                    {POSITION_TYPES.find((position) => position.value === candidate.position_type)?.label || candidate.position_type || '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="来源">{candidate.source || '-'}</Descriptions.Item>
                  <Descriptions.Item label="当前状态" span={2}>
                    <Tag color={statusConfig?.color}>{statusConfig?.label || candidate.status}</Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="简历结论" span={2}>
                    {candidate.classification ? (
                      <Space>
                        <Tag color={CLASSIFICATION_MAP[candidate.classification]?.color}>
                          {CLASSIFICATION_MAP[candidate.classification]?.label || candidate.classification}
                        </Tag>
                        {candidate.total_score != null && (
                          <Text
                            style={{
                              fontWeight: 600,
                              color: candidate.total_score >= 80 ? 'var(--color-primary)' : candidate.total_score >= 60 ? '#faad14' : '#ff4d4f',
                            }}
                          >
                            {candidate.total_score} 分
                          </Text>
                        )}
                      </Space>
                    ) : (
                      <Text type="secondary">-</Text>
                    )}
                  </Descriptions.Item>
                  <Descriptions.Item label="创建时间" span={2}>
                    {new Date(candidate.created_at).toLocaleString('zh-CN')}
                  </Descriptions.Item>
                  <Descriptions.Item label="更新时间" span={2}>
                    {new Date(candidate.updated_at).toLocaleString('zh-CN')}
                  </Descriptions.Item>
                </Descriptions>
              </Card>
            </Col>

            <Col span={8}>
              <Card
                size="small"
                title="状态时间线"
                styles={{ body: { padding: '8px 12px', maxHeight: 340, overflow: 'auto' } }}
              >
                {timeline.length === 0 ? (
                  <Empty description="暂无记录" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                ) : (
                  <Timeline
                    items={timeline.map((event) => ({
                      children: (
                        <div>
                          <Text style={{ fontSize: 13 }}>{event.description}</Text>
                          <div>
                            <Text type="secondary" style={{ fontSize: 11 }}>
                              {new Date(event.created_at).toLocaleString('zh-CN')}
                            </Text>
                          </div>
                        </div>
                      ),
                    }))}
                  />
                )}
              </Card>
            </Col>
          </Row>
        </div>
      ),
    },
    {
      key: 'resume-report',
      label: (
        <span>
          <FileTextOutlined /> 简历报告
        </span>
      ),
      children: (
        <div>
          {resumes.length === 0 ? (
            <Card>
              <Empty description="暂无简历数据，请前往工作台上传简历" />
            </Card>
          ) : (
            resumes.map((resume) => {
              const scores = parseScores(resume.ai_result_json);

              return (
                <Card
                  key={resume.id}
                  size="small"
                  style={{ marginBottom: 16 }}
                  title={(
                    <Space wrap>
                      <FileTextOutlined />
                      <span>简历 #{resume.id}</span>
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
                  )}
                  extra={(
                    <Space>
                      <Button icon={<EyeOutlined />} onClick={() => openResumePreview(resume)}>
                        查看原简历
                      </Button>
                      <Button danger icon={<DeleteOutlined />} onClick={() => handleDeleteResume(resume)}>
                        删除
                      </Button>
                    </Space>
                  )}
                >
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
                      emptyText="暂无可展示的简历文本"
                    />
                  )}
                </Card>
              );
            })
          )}
        </div>
      ),
    },
    {
      key: 'interview-report',
      label: (
        <span>
          <ExperimentOutlined /> 面试报告
        </span>
      ),
      children: (
        <div>
          {interviews.length === 0 ? (
            <Card>
              <Empty description="暂无面试记录，请前往工作台新增面试文本" />
            </Card>
          ) : (
            interviews.map((interview) => {
              const scores = parseScores(interview.ai_result_json);

              return (
                <Card
                  key={interview.id}
                  size="small"
                  style={{ marginBottom: 16 }}
                  title={(
                    <Space wrap>
                      <span style={{ fontWeight: 600 }}>{interview.round_name}</span>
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
                  )}
                  extra={(
                    <Space>
                      <Button icon={<EyeOutlined />} onClick={() => openInterviewPreview(interview)}>
                        查看原文本
                      </Button>
                      <Button danger icon={<DeleteOutlined />} onClick={() => handleDeleteInterview(interview)}>
                        删除
                      </Button>
                    </Space>
                  )}
                >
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
                      title="面试文本预览"
                      content={interview.transcript_text}
                      emptyText="暂无面试文本"
                    />
                  )}
                </Card>
              );
            })
          )}
        </div>
      ),
    },
    {
      key: 'revisions',
      label: (
        <span>
          <HistoryOutlined /> 修正记录
        </span>
      ),
      children: (
        <Card>
          <Empty description="修正记录模块将在后续版本开放" />
        </Card>
      ),
    },
    {
      key: 'attachments',
      label: (
        <span>
          <PaperClipOutlined /> 附件
        </span>
      ),
      children: (
        <Card>
          <Empty description="暂无附件" />
        </Card>
      ),
    },
  ];

  return (
    <div>
      <div className="candidate-hero">
        <Button
          icon={<ArrowLeftOutlined />}
          onClick={() => navigate('/candidates')}
          type="text"
          style={{ marginBottom: 8 }}
        >
          返回列表
        </Button>

        <div className="candidate-hero__main">
          <div className="candidate-hero__avatar">
            <UserOutlined />
          </div>
          <Title level={4} style={{ margin: 0 }}>
            {candidate.name}
          </Title>
          <Tag color={statusConfig?.color}>{statusConfig?.label || candidate.status}</Tag>

          {candidate.current_company && (
            <Text type="secondary">
              <BankOutlined style={{ marginRight: 4 }} />
              {candidate.current_company}
            </Text>
          )}

          {candidate.target_position && (
            <Text type="secondary">
              <AimOutlined style={{ marginRight: 4 }} />
              {candidate.target_position}
            </Text>
          )}

          <div className="candidate-hero__score">
            <Text type="secondary" style={{ fontSize: 12, display: 'block' }}>
              综合评分
            </Text>
            <Text
              style={{
                fontSize: 34,
                lineHeight: 1.15,
                fontWeight: 800,
                color: 'var(--color-primary)',
              }}
            >
              {candidate.total_score ?? '-'}
            </Text>
          </div>

          <Space>
            <Button
              icon={<EditOutlined />}
              onClick={() => {
                editForm.setFieldsValue(candidate);
                setEditModalOpen(true);
              }}
            >
              编辑
            </Button>
            <Button danger onClick={handleArchiveCandidate}>
              标记淘汰
            </Button>
          </Space>
        </div>
      </div>

      <div className="metric-grid candidate-detail-metrics">
        <MetricCard label="简历报告" value={resumeReportCount} hint={`${resumes.length} 份简历材料`} />
        <MetricCard label="面试报告" value={interviewReportCount} hint={`${interviews.length} 轮面试记录`} />
        <MetricCard
          label="候选状态"
          value={<span style={{ fontSize: 22 }}>{statusConfig?.label || candidate.status}</span>}
          hint="当前招聘流程节点"
        />
        <MetricCard
          label="目标岗位"
          value={<span style={{ fontSize: 22 }}>{candidate.target_position || '-'}</span>}
          hint={candidate.current_company || '候选人档案'}
        />
      </div>

      <Card className="fade-in candidate-shell" styles={{ body: { padding: 0 } }}>
        <Tabs activeKey={activeTab} onChange={setActiveTab} items={tabItems} style={{ padding: '0 16px' }} />
      </Card>

      <Modal
        title="编辑候选人信息"
        open={editModalOpen}
        onCancel={() => setEditModalOpen(false)}
        footer={null}
        width={520}
        destroyOnHidden
      >
        <Form form={editForm} layout="vertical" onFinish={handleEdit} style={{ marginTop: 16 }}>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="name" label="姓名" rules={[{ required: true, message: '请输入姓名' }]}>
                <Input placeholder="请输入姓名" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="phone" label="手机号">
                <Input placeholder="请输入手机号" />
              </Form.Item>
            </Col>
          </Row>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="position_type" label="岗位类型">
                <Select
                  placeholder="选择岗位类型"
                  options={POSITION_TYPES.map((position) => ({ label: position.label, value: position.value }))}
                />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="email" label="邮箱">
                <Input placeholder="请输入邮箱" />
              </Form.Item>
            </Col>
          </Row>
          <Row gutter={16}>
            <Col span={8}>
              <Form.Item name="gender" label="性别">
                <Select
                  placeholder="性别"
                  options={[
                    { label: '男', value: '男' },
                    { label: '女', value: '女' },
                  ]}
                />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="age" label="年龄">
                <Input type="number" placeholder="年龄" />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="city" label="城市">
                <Input placeholder="城市" />
              </Form.Item>
            </Col>
          </Row>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="current_company" label="当前公司">
                <Input placeholder="请输入当前公司" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="target_position" label="目标岗位">
                <Input placeholder="请输入目标岗位" />
              </Form.Item>
            </Col>
          </Row>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="source" label="来源">
                <Input placeholder="招聘网站 / 内推 / 校招" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="status" label="状态">
                <Select
                  placeholder="选择状态"
                  options={Object.entries(CANDIDATE_STATUSES).map(([value, config]) => ({
                    label: config.label,
                    value,
                  }))}
                />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Button style={{ marginRight: 8 }} onClick={() => setEditModalOpen(false)}>
              取消
            </Button>
            <Button type="primary" htmlType="submit" loading={updating}>
              保存修改
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      <SourcePreviewModal
        open={Boolean(previewState)}
        title={previewState?.title || '原文预览'}
        subtitle={previewState?.subtitle}
        iframeSrc={previewState?.iframeSrc}
        textContent={previewState?.textContent}
        onClose={() => setPreviewState(null)}
      />
    </div>
  );
}
