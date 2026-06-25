import { useCallback, useEffect, useMemo, useState } from 'react';
import { App, Button, Col, Form, Input, Modal, Row, Select, Tag, Typography } from 'antd';
import {
  CheckCircleOutlined,
  ClockCircleOutlined,
  FileTextOutlined,
  PlusOutlined,
  SearchOutlined,
  SolutionOutlined,
  UserAddOutlined,
  UserOutlined,
} from '@ant-design/icons';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { createCandidate, getCandidates } from '../api/candidates';
import { MetricCard, PageIntro, Surface } from '../components/ProductShell';
import type { Candidate, CandidateCreate } from '../types/candidate';
import { CANDIDATE_STATUSES, POSITION_TYPES } from '../types/candidate';

const { Text } = Typography;
type CandidateFilterKey = 'all' | 'resume' | 'interview' | 'active';

function normalizeCandidateId(value: string | null) {
  if (!value) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export default function Workspace() {
  const { message } = App.useApp();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loadingCandidates, setLoadingCandidates] = useState(false);
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [candidateFilter, setCandidateFilter] = useState<CandidateFilterKey>('all');
  const [candidateKeyword, setCandidateKeyword] = useState('');
  const [createForm] = Form.useForm();

  const selectedCandidateId = useMemo(
    () => normalizeCandidateId(searchParams.get('candidate')),
    [searchParams],
  );

  const fetchCandidates = useCallback(async () => {
    setLoadingCandidates(true);
    try {
      const response = await getCandidates({ page: 1, page_size: 100 });
      setCandidates(response.items);
    } catch {
      message.error('加载候选人列表失败');
    } finally {
      setLoadingCandidates(false);
    }
  }, [message]);

  useEffect(() => {
    void fetchCandidates();
  }, [fetchCandidates]);

  const selectedCandidate = candidates.find((candidate) => candidate.id === selectedCandidateId);
  const selectedStatus = selectedCandidate ? CANDIDATE_STATUSES[selectedCandidate.status] : null;

  const candidateMetrics = useMemo(
    () => ({
      total: candidates.length,
      resume: candidates.filter((candidate) => (candidate.resume_count || 0) > 0).length,
      interview: candidates.filter((candidate) => (candidate.interview_count || 0) > 0).length,
      active: candidates.filter((candidate) => !['hired', 'rejected'].includes(candidate.status)).length,
    }),
    [candidates],
  );

  const filteredCandidates = useMemo(() => {
    const keyword = candidateKeyword.trim().toLowerCase();
    return candidates.filter((candidate) => {
      if (candidateFilter === 'resume' && !(candidate.resume_count || 0)) return false;
      if (candidateFilter === 'interview' && !(candidate.interview_count || 0)) return false;
      if (candidateFilter === 'active' && ['hired', 'rejected'].includes(candidate.status)) return false;

      if (!keyword) return true;
      const haystack = [
        candidate.name,
        candidate.current_company,
        candidate.target_position,
        candidate.phone,
        candidate.city,
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(keyword);
    });
  }, [candidateFilter, candidateKeyword, candidates]);

  const updateCandidateSearch = useCallback(
    (candidateId: number | null) => {
      const nextParams = new URLSearchParams(searchParams);
      if (candidateId) {
        nextParams.set('candidate', String(candidateId));
      } else {
        nextParams.delete('candidate');
      }
      setSearchParams(nextParams);
    },
    [searchParams, setSearchParams],
  );

  const handleCreateCandidate = async (values: CandidateCreate) => {
    setCreating(true);
    try {
      await createCandidate(values);
      message.success('候选人创建成功');
      setCreateModalOpen(false);
      createForm.resetFields();
      await fetchCandidates();
    } catch {
      message.error('创建候选人失败');
    } finally {
      setCreating(false);
    }
  };

  return (
    <div>
      <PageIntro
        eyebrow="Workspace Hub"
        title="工作台"
        description="先选择这次要处理的候选人，再进入简历工作台或面试工作台，流程会更清楚也更专注。"
        actions={(
          <Button type="primary" ghost icon={<UserAddOutlined />} onClick={() => setCreateModalOpen(true)}>
            新增候选人
          </Button>
        )}
      />

      <div className="metric-grid">
        <MetricCard label="候选人总数" value={candidateMetrics.total} hint="当前可操作档案" />
        <MetricCard label="已有简历" value={candidateMetrics.resume} hint="已经进入简历流程" />
        <MetricCard label="已有面试" value={candidateMetrics.interview} hint="已经进入面试流程" />
        <MetricCard label="进行中" value={candidateMetrics.active} hint="未淘汰且未入职" />
      </div>

      <Surface className="candidate-selector-console">
        <div className="candidate-hub">
          <div className="candidate-hub__hero">
            <div className="candidate-hub__selected">
              <div className="candidate-hub__selected-label">
                <UserOutlined style={{ color: 'var(--color-primary)' }} />
                <Text strong>候选人操作入口</Text>
              </div>

              {selectedCandidate ? (
                <>
                  <div className="candidate-hub__selected-head">
                    <div>
                      <div className="candidate-hub__selected-name">{selectedCandidate.name}</div>
                      <div className="candidate-hub__selected-meta">
                        {selectedCandidate.current_company || '未填写当前公司'}
                        <span>·</span>
                        {selectedCandidate.target_position || selectedCandidate.position_type || '未设置目标岗位'}
                      </div>
                    </div>
                    <div className="candidate-hub__selected-side">
                      <Tag color={selectedStatus?.color}>{selectedStatus?.label || selectedCandidate.status}</Tag>
                      {selectedCandidate.total_score != null && (
                        <div className="candidate-hub__score">{selectedCandidate.total_score} 分</div>
                      )}
                    </div>
                  </div>

                  <div className="candidate-hub__chips">
                    <span className="candidate-chip">
                      <FileTextOutlined />
                      简历 {selectedCandidate.resume_count || 0}
                    </span>
                    <span className="candidate-chip">
                      <SolutionOutlined />
                      面试 {selectedCandidate.interview_count || 0}
                    </span>
                    <span className="candidate-chip">
                      <CheckCircleOutlined />
                      报告 {(selectedCandidate.resume_report_count || 0) + (selectedCandidate.interview_report_count || 0)}
                    </span>
                    <span className="candidate-chip">
                      <ClockCircleOutlined />
                      {selectedCandidate.latest_interview_round || '尚未面试'}
                    </span>
                  </div>

                  <div className="candidate-hub__entry-actions">
                    <Button type="primary" icon={<FileTextOutlined />} onClick={() => navigate(`/workspace/${selectedCandidate.id}/resumes`)}>
                      进入简历工作台
                    </Button>
                    <Button icon={<SolutionOutlined />} onClick={() => navigate(`/workspace/${selectedCandidate.id}/interviews`)}>
                      进入面试工作台
                    </Button>
                  </div>
                </>
              ) : (
                <div className="candidate-hub__placeholder">
                  点击下方任一候选人卡片，先锁定这次要处理的人选，再决定进入简历还是面试工作流。
                </div>
              )}
            </div>

            <div className="candidate-hub__controls">
              <div className="candidate-hub__controls-title">候选人筛选</div>
              <Input
                allowClear
                prefix={<SearchOutlined style={{ color: 'var(--color-text-light)' }} />}
                placeholder="按姓名、公司、岗位、手机号搜索"
                value={candidateKeyword}
                onChange={(event) => setCandidateKeyword(event.target.value)}
              />
              <div className="candidate-filter-row">
                <Button type={candidateFilter === 'all' ? 'primary' : 'default'} onClick={() => setCandidateFilter('all')}>
                  全部 {candidateMetrics.total}
                </Button>
                <Button type={candidateFilter === 'resume' ? 'primary' : 'default'} onClick={() => setCandidateFilter('resume')}>
                  有简历 {candidateMetrics.resume}
                </Button>
                <Button type={candidateFilter === 'interview' ? 'primary' : 'default'} onClick={() => setCandidateFilter('interview')}>
                  有面试 {candidateMetrics.interview}
                </Button>
                <Button type={candidateFilter === 'active' ? 'primary' : 'default'} onClick={() => setCandidateFilter('active')}>
                  进行中 {candidateMetrics.active}
                </Button>
              </div>
              <Select
                showSearch
                allowClear
                placeholder="快速定位候选人"
                style={{ width: '100%' }}
                loading={loadingCandidates}
                value={selectedCandidateId ?? undefined}
                onChange={(value) => updateCandidateSearch(value ?? null)}
                filterOption={(input, option) => (option?.label as string)?.toLowerCase().includes(input.toLowerCase())}
                options={candidates.map((candidate) => ({
                  value: candidate.id,
                  label: `${candidate.name}${candidate.current_company ? ` (${candidate.current_company})` : ''}`,
                }))}
              />
            </div>
          </div>

          <div className="candidate-roster">
            {filteredCandidates.length === 0 ? (
              <div className="candidate-roster__empty">当前筛选条件下没有匹配的候选人。</div>
            ) : (
              filteredCandidates.map((candidate) => {
                const status = CANDIDATE_STATUSES[candidate.status];
                const selected = candidate.id === selectedCandidateId;
                return (
                  <button
                    key={candidate.id}
                    type="button"
                    className={`candidate-roster-card${selected ? ' candidate-roster-card--active' : ''}`}
                    onClick={() => updateCandidateSearch(candidate.id)}
                  >
                    <div className="candidate-roster-card__head">
                      <div>
                        <div className="candidate-roster-card__name">{candidate.name}</div>
                        <div className="candidate-roster-card__company">
                          {candidate.current_company || '未填写当前公司'}
                        </div>
                      </div>
                      <Tag color={status?.color}>{status?.label || candidate.status}</Tag>
                    </div>

                    <div className="candidate-roster-card__body">
                      <div className="candidate-roster-card__position">
                        {candidate.target_position || candidate.position_type || '未设置目标岗位'}
                      </div>
                      <div className="candidate-roster-card__subline">
                        {candidate.city || '城市未填写'}
                        {candidate.classification ? ` · ${candidate.classification}` : ''}
                      </div>
                    </div>

                    <div className="candidate-roster-card__stats">
                      <span>简历 {candidate.resume_count || 0}</span>
                      <span>面试 {candidate.interview_count || 0}</span>
                      <span>报告 {(candidate.resume_report_count || 0) + (candidate.interview_report_count || 0)}</span>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>
      </Surface>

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
                <Input placeholder="招聘网站 / 内推 / 校招" />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Button style={{ marginRight: 8 }} onClick={() => setCreateModalOpen(false)}>
              取消
            </Button>
            <Button type="primary" htmlType="submit" loading={creating}>
              创建候选人
            </Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
