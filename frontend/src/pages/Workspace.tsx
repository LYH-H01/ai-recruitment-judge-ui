import { useState, useEffect, useCallback } from 'react';
import {
  Card, Select, Button, Upload, Row, Col, Typography, Space, Tag,
  Modal, Input, Empty, Spin, Divider, Alert, Form, App,
} from 'antd';
import {
  UploadOutlined, FileTextOutlined, ThunderboltOutlined, PlusOutlined,
  UserOutlined, InboxOutlined, SendOutlined,
  UserAddOutlined, PaperClipOutlined,
} from '@ant-design/icons';
import { getCandidates, createCandidate } from '../api/candidates';
import { getResumes, uploadResume, analyzeResume } from '../api/resumes';
import { getInterviews, createInterview, evaluateInterview } from '../api/interviews';
import type { Candidate } from '../types/candidate';
import type { Resume } from '../types/resume';
import type { Interview, InterviewCreate } from '../types/interview';
import { POSITION_TYPES } from '../types/candidate';
import { CLASSIFICATION_MAP } from '../types/resume';
import { ROUND_TYPES } from '../types/interview';
import MarkdownReport from '../components/MarkdownReport';
import ScoreTable from '../components/ScoreTable';
import TaskStatus from '../components/TaskStatus';

const { Title, Text } = Typography;
const { TextArea } = Input;
const { Dragger } = Upload;

export default function Workspace() {
  const { message } = App.useApp();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [selectedCandidateId, setSelectedCandidateId] = useState<number | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [loadingCandidates, setLoadingCandidates] = useState(false);
  const [loadingData, setLoadingData] = useState(false);
  const [currentTaskId, setCurrentTaskId] = useState<number | null>(null);
  const [analyzingResumeId, setAnalyzingResumeId] = useState<number | null>(null);
  const [uploading, setUploading] = useState(false);

  // 面试录入（直接放在页面上）
  const [interviewForm, setInterviewForm] = useState<InterviewCreate>({
    round_type: 'first',
    transcript_text: '',
  });
  const [submittingInterview, setSubmittingInterview] = useState(false);

  // Create candidate modal
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [createForm] = Form.useForm();
  const [creating, setCreating] = useState(false);

  // Load candidates list
  useEffect(() => {
    setLoadingCandidates(true);
    getCandidates({ page: 1, page_size: 100 })
      .then((res) => setCandidates(res.items))
      .catch(() => message.error('加载候选人列表失败'))
      .finally(() => setLoadingCandidates(false));
  }, []);

  // Load resumes & interviews for selected candidate
  const fetchData = useCallback(async () => {
    if (!selectedCandidateId) return;
    setLoadingData(true);
    try {
      const [res, iv] = await Promise.all([
        getResumes(selectedCandidateId),
        getInterviews(selectedCandidateId),
      ]);
      setResumes(res);
      setInterviews(iv);
    } catch {
      message.error('获取数据失败');
    } finally {
      setLoadingData(false);
    }
  }, [selectedCandidateId]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const selectedCandidate = candidates.find((c) => c.id === selectedCandidateId);

  // Score parsing
  const parseScores = (resultJson: string) => {
    try {
      const data = JSON.parse(resultJson);
      if (data.scores) return data.scores;
      return [];
    } catch {
      return [];
    }
  };

  // Resume upload via Dragger
  const handleUploadResume = async (file: File) => {
    if (!selectedCandidateId) {
      message.warning('请先选择候选人');
      return false;
    }
    setUploading(true);
    try {
      await uploadResume(selectedCandidateId, file);
      message.success(`简历"${file.name}"上传成功`);
      fetchData();
      return true;
    } catch {
      message.error('上传失败');
      return false;
    } finally {
      setUploading(false);
    }
  };

  // Resume analysis
  const handleAnalyzeResume = async (resumeId: number) => {
    if (!selectedCandidateId) return;
    setAnalyzingResumeId(resumeId);
    try {
      const result = await analyzeResume(selectedCandidateId, resumeId);
      setCurrentTaskId(result.task_id);
      message.success('AI分析任务已创建');
    } catch {
      message.error('创建分析任务失败');
    }
  };

  // Interview — 页面直接提交
  const handleCreateInterview = async () => {
    if (!selectedCandidateId) return;
    if (!interviewForm.transcript_text.trim()) {
      message.warning('请输入面试文本');
      return;
    }
    setSubmittingInterview(true);
    try {
      await createInterview(selectedCandidateId, interviewForm);
      message.success('面试记录创建成功');
      setInterviewForm({ round_type: 'first', transcript_text: '' });
      fetchData();
    } catch {
      message.error('创建面试记录失败');
    } finally {
      setSubmittingInterview(false);
    }
  };

  const handleEvaluateInterview = async (interviewId: number) => {
    if (!selectedCandidateId) return;
    try {
      const result = await evaluateInterview(selectedCandidateId, interviewId);
      setCurrentTaskId(result.task_id);
      message.success('AI评价任务已创建');
    } catch {
      message.error('创建评价任务失败');
    }
  };

  // Create candidate
  const handleCreateCandidate = async (values: any) => {
    setCreating(true);
    try {
      await createCandidate(values);
      message.success('候选人创建成功');
      setCreateModalOpen(false);
      createForm.resetFields();
      const res = await getCandidates({ page: 1, page_size: 100 });
      setCandidates(res.items);
    } catch {
      message.error('创建失败');
    } finally {
      setCreating(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <Title level={4} style={{ margin: 0 }}>工作台</Title>
        <Text type="secondary">选择候选人 → 上传简历进行AI筛选 / 录入面试文本进行AI评价</Text>
      </div>

      {/* ===================== 候选人选择器 ===================== */}
      <Card size="small" style={{ marginBottom: 16, background: '#f8f9fc' }}>
        <Row gutter={[16, 8]} align="middle">
          <Col flex="auto">
            <Space wrap>
              <UserOutlined style={{ fontSize: 16, color: 'var(--color-navy)' }} />
              <Text strong>选择候选人：</Text>
              <Select
                showSearch
                allowClear
                placeholder="搜索并选择候选人"
                style={{ width: 320 }}
                loading={loadingCandidates}
                value={selectedCandidateId}
                onChange={(val) => setSelectedCandidateId(val)}
                filterOption={(input, option) =>
                  (option?.label as string)?.toLowerCase().includes(input.toLowerCase())
                }
                options={candidates.map((c) => ({
                  value: c.id,
                  label: `${c.name} ${c.current_company ? `(${c.current_company})` : ''}`,
                }))}
              />
              {selectedCandidate && (
                <>
                  <Tag>{selectedCandidate.position_type}</Tag>
                  {selectedCandidate.total_score != null && (
                    <Text style={{ fontWeight: 700, color: selectedCandidate.total_score >= 80 ? '#52c41a' : '#faad14' }}>
                      {selectedCandidate.total_score}分
                    </Text>
                  )}
                </>
              )}
            </Space>
          </Col>
          <Col>
            <Button type="primary" ghost icon={<UserAddOutlined />} onClick={() => setCreateModalOpen(true)}>
              新增候选人
            </Button>
          </Col>
        </Row>
      </Card>

      {!selectedCandidateId ? (
        <Card>
          <Empty description="请先选择候选人" image={Empty.PRESENTED_IMAGE_SIMPLE} />
        </Card>
      ) : (
        <Spin spinning={loadingData}>
          <Row gutter={16}>

            {/* ===================== 左栏：简历管理 ===================== */}
            <Col span={12}>
              {/* --- 简历上传区（直接展示） --- */}
              <Card
                size="small"
                style={{ marginBottom: 16, borderStyle: 'dashed' }}
                styles={{
                  body: { padding: 16 },
                }}
              >
                <Space style={{ marginBottom: 12 }}>
                  <PaperClipOutlined style={{ fontSize: 16, color: 'var(--color-amber-dark)' }} />
                  <Text strong style={{ fontSize: 14 }}>上传简历</Text>
                  <Text type="secondary">支持 PDF / DOC / DOCX / TXT</Text>
                </Space>
                <Dragger
                  name="file"
                  accept=".pdf,.doc,.docx,.txt"
                  showUploadList={false}
                  customRequest={({ file }) => {
                    handleUploadResume(file as File);
                    return { abort: () => {} };
                  }}
                  disabled={uploading}
                  style={{ background: '#fafafa' }}
                >
                  {uploading ? (
                    <Spin><div style={{ padding: 40, textAlign: 'center' }}>上传中...</div></Spin>
                  ) : (
                    <>
                      <p className="ant-upload-drag-icon">
                        <InboxOutlined />
                      </p>
                      <p className="ant-upload-text">点击或拖拽简历文件到此区域</p>
                      <p className="ant-upload-hint">
                        支持 PDF、Word 或纯文本格式
                      </p>
                    </>
                  )}
                </Dragger>
              </Card>

              {/* --- 已有简历列表 --- */}
              <Card
                size="small"
                title={
                  <Space>
                    <FileTextOutlined style={{ color: 'var(--color-amber-dark)' }} />
                    <span>已有简历</span>
                    <Tag>{resumes.length}</Tag>
                  </Space>
                }
              >
                {resumes.length === 0 ? (
                  <Empty description="暂无简历，请在上方区域上传" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                ) : (
                  resumes.map((resume) => {
                    const scores = parseScores(resume.ai_result_json);
                    return (
                      <div key={resume.id} style={{
                        border: '1px solid var(--color-border)',
                        borderRadius: 8,
                        padding: 12,
                        marginBottom: 12,
                        background: '#fafafa',
                      }}>
                        <Space style={{ marginBottom: 8, width: '100%', justifyContent: 'space-between' }}>
                          <Space>
                            <FileTextOutlined />
                            <Text strong>简历 #{resume.id}</Text>
                            {resume.classification && (
                              <Tag color={CLASSIFICATION_MAP[resume.classification]?.color}>
                                {resume.classification}
                              </Tag>
                            )}
                            {resume.total_score != null && (
                              <Text style={{
                                fontWeight: 700,
                                color: resume.total_score >= 80 ? '#52c41a'
                                  : resume.total_score >= 60 ? '#faad14' : '#ff4d4f',
                              }}>
                                {resume.total_score}分
                              </Text>
                            )}
                          </Space>
                          {!resume.ai_report_markdown && (
                            <Button
                              type="primary"
                              size="small"
                              icon={<ThunderboltOutlined />}
                              loading={analyzingResumeId === resume.id}
                              onClick={() => handleAnalyzeResume(resume.id)}
                            >
                              AI筛选
                            </Button>
                          )}
                        </Space>

                        {currentTaskId && analyzingResumeId === resume.id && (
                          <div style={{ marginBottom: 8 }}>
                            <TaskStatus
                              taskId={currentTaskId}
                              onComplete={() => { fetchData(); setCurrentTaskId(null); setAnalyzingResumeId(null); }}
                            />
                          </div>
                        )}

                        {resume.ai_report_markdown ? (
                          <div>
                            <MarkdownReport content={resume.ai_report_markdown} title="AI分析报告" />
                            {scores.length > 0 && (
                              <div style={{ marginTop: 12 }}>
                                <ScoreTable scores={scores} totalScore={resume.total_score} />
                              </div>
                            )}
                          </div>
                        ) : (
                          resume.raw_text && (
                            <div>
                              <Text type="secondary" style={{ fontSize: 12 }}>简历文本预览</Text>
                              <div style={{
                                maxHeight: 200,
                                overflow: 'auto',
                                padding: 8,
                                background: '#fff',
                                borderRadius: 6,
                                marginTop: 4,
                                fontSize: 13,
                                lineHeight: 1.6,
                                whiteSpace: 'pre-wrap',
                              }}>
                                {resume.raw_text}
                              </div>
                            </div>
                          )
                        )}
                      </div>
                    );
                  })
                )}
              </Card>
            </Col>

            {/* ===================== 右栏：面试管理 ===================== */}
            <Col span={12}>
              {/* --- 面试录入区（直接展示） --- */}
              <Card
                size="small"
                style={{ marginBottom: 16, borderStyle: 'dashed' }}
                styles={{
                  body: { padding: 16 },
                }}
              >
                <Space style={{ marginBottom: 12 }}>
                  <PlusOutlined style={{ fontSize: 16, color: '#52c41a' }} />
                  <Text strong style={{ fontSize: 14 }}>录入面试文本</Text>
                  <Text type="secondary">填写面试记录后提交，AI自动评价</Text>
                </Space>

                <Space direction="vertical" style={{ width: '100%' }}>
                  <Row gutter={12}>
                    <Col span={12}>
                      <Select
                        value={interviewForm.round_type}
                        onChange={(v) => setInterviewForm(f => ({ ...f, round_type: v }))}
                        options={ROUND_TYPES.map(r => ({ label: r.label, value: r.value }))}
                        style={{ width: '100%' }}
                        placeholder="选择面试轮次"
                      />
                    </Col>
                    <Col span={12}>
                      <Input
                        placeholder="面试官姓名（选填）"
                        value={interviewForm.interviewer}
                        onChange={(e) => setInterviewForm(f => ({ ...f, interviewer: e.target.value }))}
                      />
                    </Col>
                  </Row>
                  <TextArea
                    rows={6}
                    placeholder="粘贴面试文本内容..."
                    value={interviewForm.transcript_text}
                    onChange={(e) => setInterviewForm(f => ({ ...f, transcript_text: e.target.value }))}
                  />
                  <div style={{ textAlign: 'right' }}>
                    <Space>
                      <Button
                        onClick={() => setInterviewForm({ round_type: 'first', transcript_text: '' })}
                      >
                        清空
                      </Button>
                      <Button
                        type="primary"
                        icon={<SendOutlined />}
                        loading={submittingInterview}
                        onClick={handleCreateInterview}
                        style={{ background: '#52c41a', borderColor: '#52c41a' }}
                      >
                        提交并AI评价
                      </Button>
                    </Space>
                  </div>
                </Space>
              </Card>

              {/* --- 已有面试记录 --- */}
              <Card
                size="small"
                title={
                  <Space>
                    <FileTextOutlined style={{ color: '#52c41a' }} />
                    <span>面试记录</span>
                    <Tag>{interviews.length}</Tag>
                  </Space>
                }
              >
                {interviews.length === 0 ? (
                  <Empty description="暂无面试记录，请在上方录入" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                ) : (
                  interviews.map((iv) => {
                    const scores = parseScores(iv.ai_result_json);
                    return (
                      <div key={iv.id} style={{
                        border: '1px solid var(--color-border)',
                        borderRadius: 8,
                        padding: 12,
                        marginBottom: 12,
                        background: '#fafafa',
                      }}>
                        <Space style={{ marginBottom: 8, width: '100%', justifyContent: 'space-between' }}>
                          <Space>
                            <span style={{ fontWeight: 600 }}>{iv.round_name}</span>
                            <Tag>{iv.round_type}</Tag>
                            {iv.interviewer && <Text type="secondary">面试官: {iv.interviewer}</Text>}
                            {iv.total_score != null && (
                              <Text style={{
                                fontWeight: 700,
                                color: iv.total_score >= 80 ? '#52c41a'
                                  : iv.total_score >= 60 ? '#faad14' : '#ff4d4f',
                              }}>
                                {iv.total_score}分
                              </Text>
                            )}
                          </Space>
                          {iv.status === 'pending' && (
                            <Button
                              type="primary"
                              size="small"
                              icon={<ThunderboltOutlined />}
                              onClick={() => handleEvaluateInterview(iv.id)}
                            >
                              AI评价
                            </Button>
                          )}
                        </Space>

                        {iv.ai_report_markdown ? (
                          <div>
                            <MarkdownReport content={iv.ai_report_markdown} title={`${iv.round_name}AI评价报告`} />
                            {scores.length > 0 && (
                              <div style={{ marginTop: 12 }}>
                                <ScoreTable scores={scores} totalScore={iv.total_score} title="面试评分" />
                              </div>
                            )}
                          </div>
                        ) : (
                          <div>
                            <Text type="secondary" style={{ fontSize: 12 }}>面试文本</Text>
                            <div style={{
                              maxHeight: 200,
                              overflow: 'auto',
                              padding: 8,
                              background: '#fff',
                              borderRadius: 6,
                              marginTop: 4,
                              fontSize: 13,
                              lineHeight: 1.6,
                              whiteSpace: 'pre-wrap',
                            }}>
                              {iv.transcript_text || '暂无面试文本'}
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })
                )}
              </Card>
            </Col>
          </Row>
        </Spin>
      )}

      {/* ===================== 新增候选人弹窗 ===================== */}
      <Modal
        title="新增候选人"
        open={createModalOpen}
        onCancel={() => setCreateModalOpen(false)}
        footer={null}
        width={520}
        destroyOnHidden
      >
        <Form
          form={createForm}
          layout="vertical"
          onFinish={handleCreateCandidate}
          style={{ marginTop: 16 }}
        >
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
                  options={POSITION_TYPES.map(p => ({ label: p.label, value: p.value }))}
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
              <Form.Item name="city" label="城市">
                <Input placeholder="请输入城市" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="source" label="来源">
                <Input placeholder="招聘网站/内推等" />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Button style={{ marginRight: 8 }} onClick={() => setCreateModalOpen(false)}>取消</Button>
            <Button type="primary" htmlType="submit" loading={creating}>创建</Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
