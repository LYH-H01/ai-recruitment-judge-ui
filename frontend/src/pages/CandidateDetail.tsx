import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card, Tabs, Descriptions, Tag, Button, Spin, Typography, message,
  Space, Timeline, Empty, Row, Col, Modal, Form, Input, Select, Divider,
} from 'antd';
import {
  ArrowLeftOutlined, EditOutlined,
  HistoryOutlined, PaperClipOutlined,
  UserOutlined, PhoneOutlined, MailOutlined, EnvironmentOutlined,
  BankOutlined, AimOutlined, FileTextOutlined, ExperimentOutlined,
} from '@ant-design/icons';
import { getCandidate, updateCandidate, getCandidateTimeline } from '../api/candidates';
import { getResumes } from '../api/resumes';
import { getInterviews } from '../api/interviews';
import type { Candidate, TimelineEvent, CandidateUpdate } from '../types/candidate';
import type { Resume } from '../types/resume';
import type { Interview } from '../types/interview';
import { POSITION_TYPES, CANDIDATE_STATUSES } from '../types/candidate';
import { CLASSIFICATION_MAP } from '../types/resume';
import MarkdownReport from '../components/MarkdownReport';
import ScoreTable from '../components/ScoreTable';

const { Title, Text } = Typography;

export default function CandidateDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [activeTab, setActiveTab] = useState('basic');

  // Edit modal
  const [editModalOpen, setEditModalOpen] = useState(false);
  const [editForm] = Form.useForm();
  const [updating, setUpdating] = useState(false);

  const fetchData = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    try {
      const [cand, tl, res, iv] = await Promise.all([
        getCandidate(Number(id)),
        getCandidateTimeline(Number(id)),
        getResumes(Number(id)),
        getInterviews(Number(id)),
      ]);
      setCandidate(cand);
      setTimeline(tl.events);
      setResumes(res);
      setInterviews(iv);
    } catch {
      message.error('获取候选人信息失败');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const parseScores = (resultJson: string) => {
    try {
      const data = JSON.parse(resultJson);
      if (data.scores) return data.scores;
      return [];
    } catch {
      return [];
    }
  };

  const handleEdit = async (values: CandidateUpdate) => {
    if (!id) return;
    setUpdating(true);
    try {
      await updateCandidate(Number(id), values);
      message.success('候选人信息已更新');
      setEditModalOpen(false);
      fetchData();
    } catch {
      message.error('更新失败');
    } finally {
      setUpdating(false);
    }
  };

  const handleDelete = () => {
    if (!id) return;
    Modal.confirm({
      title: '确认删除',
      content: `确定要删除候选人"${candidate?.name}"吗？相关简历和面试数据也将被删除。`,
      okText: '删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          await updateCandidate(Number(id), { status: 'rejected' } as any);
          message.success('候选人已淘汰');
          fetchData();
        } catch {
          message.error('操作失败');
        }
      },
    });
  };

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
        <Button onClick={() => navigate('/candidates')} style={{ marginTop: 16 }}>返回列表</Button>
      </div>
    );
  }

  const statusConfig = CANDIDATE_STATUSES[candidate.status];

  const tabItems = [
    {
      key: 'basic',
      label: <span><UserOutlined /> 基础信息</span>,
      children: (
        <div>
          {/* 报告概览快捷卡片 */}
          <Row gutter={16} style={{ marginBottom: 16 }}>
            <Col span={12}>
              <Card size="small" style={{ background: '#f8f9fc' }}>
                <Space>
                  <FileTextOutlined style={{ fontSize: 20, color: 'var(--color-amber-dark)' }} />
                  <div>
                    <Text type="secondary" style={{ fontSize: 12 }}>简历报告</Text>
                    <br />
                    {resumes.some(r => r.ai_report_markdown) ? (
                      <Text style={{ fontWeight: 600, color: '#52c41a' }}>✓ 已有 {resumes.filter(r => r.ai_report_markdown).length} 份报告</Text>
                    ) : resumes.length > 0 ? (
                      <Text type="secondary">待 AI 分析</Text>
                    ) : (
                      <Text type="secondary">未上传</Text>
                    )}
                  </div>
                </Space>
              </Card>
            </Col>
            <Col span={12}>
              <Card size="small" style={{ background: '#f8f9fc' }}>
                <Space>
                  <ExperimentOutlined style={{ fontSize: 20, color: '#52c41a' }} />
                  <div>
                    <Text type="secondary" style={{ fontSize: 12 }}>面试报告</Text>
                    <br />
                    {interviews.some(iv => iv.ai_report_markdown) ? (
                      <Text style={{ fontWeight: 600, color: '#52c41a' }}>✓ 已有 {interviews.filter(iv => iv.ai_report_markdown).length} 份报告</Text>
                    ) : interviews.length > 0 ? (
                      <Text type="secondary">待 AI 评价</Text>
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
                <Descriptions column={2} size="small" bordered
                  labelStyle={{ fontWeight: 500, color: 'var(--color-text-secondary)', fontSize: 13, background: '#f8f9fc', width: 100 }}
                  contentStyle={{ fontSize: 13 }}
                >
                  <Descriptions.Item label="姓名">
                    <Text strong style={{ fontSize: 15 }}>{candidate.name}</Text>
                  </Descriptions.Item>
                  <Descriptions.Item label="性别">{candidate.gender || '-'}</Descriptions.Item>
                  <Descriptions.Item label="手机号">{candidate.phone || '-'}</Descriptions.Item>
                  <Descriptions.Item label="邮箱">{candidate.email || '-'}</Descriptions.Item>
                  <Descriptions.Item label="年龄">{candidate.age ?? '-'}</Descriptions.Item>
                  <Descriptions.Item label="城市">{candidate.city || '-'}</Descriptions.Item>
                  <Descriptions.Item label="当前公司">{candidate.current_company || '-'}</Descriptions.Item>
                  <Descriptions.Item label="目标岗位">{candidate.target_position || '-'}</Descriptions.Item>
                  <Descriptions.Item label="岗位类型">
                    {POSITION_TYPES.find(p => p.value === candidate.position_type)?.label || candidate.position_type || '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="来源">{candidate.source || '-'}</Descriptions.Item>
                  <Descriptions.Item label="当前状态" span={2}>
                    <Tag color={statusConfig?.color}>{statusConfig?.label || candidate.status}</Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="简历结论" span={2}>
                    {candidate.classification ? (
                      <Space>
                        <Tag color={CLASSIFICATION_MAP[candidate.classification]?.color}>{candidate.classification}</Tag>
                        {candidate.total_score != null && (
                          <Text style={{ fontWeight: 600, color: candidate.total_score >= 80 ? '#52c41a' : candidate.total_score >= 60 ? '#faad14' : '#ff4d4f' }}>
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
              <Card size="small" title="状态时间线" styles={{ body: { padding: '8px 12px', maxHeight: 340, overflow: 'auto' } }}>
                {timeline.length === 0 ? (
                  <Empty description="暂无记录" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                ) : (
                  <Timeline
                    items={timeline.map((e) => ({
                      children: (
                        <div>
                          <Text style={{ fontSize: 13 }}>{e.description}</Text>
                          <div><Text type="secondary" style={{ fontSize: 11 }}>{new Date(e.created_at).toLocaleString('zh-CN')}</Text></div>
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
      label: <span><FileTextOutlined /> 简历报告</span>,
      children: (
        <div>
          {resumes.length === 0 ? (
            <Card><Empty description="暂无简历数据，请前往工作台上传简历" /></Card>
          ) : (
            resumes.map((resume) => {
              const scores = parseScores(resume.ai_result_json);
              return (
                <Card
                  key={resume.id}
                  size="small"
                  style={{ marginBottom: 16 }}
                  title={
                    <Space>
                      <FileTextOutlined />
                      <span>简历 #{resume.id}</span>
                      {resume.classification && (
                        <Tag color={CLASSIFICATION_MAP[resume.classification]?.color}>
                          {resume.classification}
                        </Tag>
                      )}
                      {resume.total_score != null && (
                        <Text style={{ fontWeight: 700, color: resume.total_score >= 80 ? '#52c41a' : resume.total_score >= 60 ? '#faad14' : '#ff4d4f' }}>
                          {resume.total_score}分
                        </Text>
                      )}
                    </Space>
                  }
                >
                  {resume.ai_report_markdown ? (
                    <Row gutter={16}>
                      <Col span={scores.length > 0 ? 16 : 24}>
                        <MarkdownReport content={resume.ai_report_markdown} title="AI分析报告" />
                      </Col>
                      {scores.length > 0 && (
                        <Col span={8}>
                          <ScoreTable scores={scores} totalScore={resume.total_score} />
                        </Col>
                      )}
                    </Row>
                  ) : (
                    <div>
                      <Text type="secondary">简历文本预览（尚未进行 AI 分析）</Text>
                      <div style={{
                        maxHeight: 200,
                        overflow: 'auto',
                        padding: 12,
                        background: '#f8f9fc',
                        borderRadius: 8,
                        marginTop: 8,
                        fontSize: 13,
                        lineHeight: 1.7,
                        whiteSpace: 'pre-wrap',
                      }}>
                        {resume.raw_text || '暂无文本内容'}
                      </div>
                    </div>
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
      label: <span><ExperimentOutlined /> 面试报告</span>,
      children: (
        <div>
          {interviews.length === 0 ? (
            <Card><Empty description="暂无面试数据，请前往工作台新增面试" /></Card>
          ) : (
            interviews.map((iv) => {
              const scores = parseScores(iv.ai_result_json);
              return (
                <Card
                  key={iv.id}
                  size="small"
                  style={{ marginBottom: 16 }}
                  title={
                    <Space>
                      <span style={{ fontWeight: 600 }}>{iv.round_name}</span>
                      <Tag>{iv.round_type}</Tag>
                      {iv.interviewer && <Text type="secondary">面试官: {iv.interviewer}</Text>}
                      {iv.total_score != null && (
                        <Text style={{ fontWeight: 700, color: iv.total_score >= 80 ? '#52c41a' : '#faad14' }}>
                          {iv.total_score}分
                        </Text>
                      )}
                    </Space>
                  }
                >
                  {iv.ai_report_markdown ? (
                    <Row gutter={16}>
                      <Col span={scores.length > 0 ? 16 : 24}>
                        <MarkdownReport content={iv.ai_report_markdown} title={`${iv.round_name}AI评价报告`} />
                      </Col>
                      {scores.length > 0 && (
                        <Col span={8}>
                          <ScoreTable scores={scores} totalScore={iv.total_score} title="面试评分" />
                        </Col>
                      )}
                    </Row>
                  ) : (
                    <div>
                      <Text type="secondary">面试文本（尚未进行 AI 评价）</Text>
                      <div style={{
                        maxHeight: 200,
                        overflow: 'auto',
                        padding: 12,
                        background: '#f8f9fc',
                        borderRadius: 8,
                        marginTop: 8,
                        fontSize: 13,
                        lineHeight: 1.7,
                        whiteSpace: 'pre-wrap',
                      }}>
                        {iv.transcript_text || '暂无面试文本'}
                      </div>
                    </div>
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
      label: <span><HistoryOutlined /> 修正记录</span>,
      children: (
        <Card>
          <Empty description="修正功能将在后续版本中提供" />
        </Card>
      ),
    },
    {
      key: 'attachments',
      label: <span><PaperClipOutlined /> 附件</span>,
      children: (
        <Card>
          <Empty description="暂无附件" />
        </Card>
      ),
    },
  ];

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <Button
          icon={<ArrowLeftOutlined />}
          onClick={() => navigate('/candidates')}
          type="text"
          style={{ marginBottom: 8 }}
        >
          返回列表
        </Button>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
          <Title level={4} style={{ margin: 0 }}>{candidate.name}</Title>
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
          <div style={{ marginLeft: 'auto' }}>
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
            </Space>
          </div>
        </div>
      </div>

      <Card className="fade-in" styles={{ body: { padding: 0 } }}>
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={tabItems}
          style={{ padding: '0 16px' }}
        />
      </Card>

      {/* Edit Modal */}
      <Modal
        title="编辑候选人信息"
        open={editModalOpen}
        onCancel={() => setEditModalOpen(false)}
        footer={null}
        width={520}
        destroyOnHidden
      >
        <Form
          form={editForm}
          layout="vertical"
          onFinish={handleEdit}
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
            <Col span={8}>
              <Form.Item name="gender" label="性别">
                <Select placeholder="性别" options={[
                  { label: '男', value: '男' },
                  { label: '女', value: '女' },
                ]} />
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
                <Input placeholder="招聘网站/内推等" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="status" label="状态">
                <Select
                  placeholder="选择状态"
                  options={Object.entries(CANDIDATE_STATUSES).map(([k, v]) => ({ label: v.label, value: k }))}
                />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Button style={{ marginRight: 8 }} onClick={() => setEditModalOpen(false)}>取消</Button>
            <Button type="primary" htmlType="submit" loading={updating}>保存修改</Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
