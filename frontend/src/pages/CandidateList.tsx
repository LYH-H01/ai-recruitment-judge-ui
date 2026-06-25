import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Table, Alert, Button, Input, Select, Space, Tag, Typography, Row, Col, Modal, Form, message, Popconfirm, Tooltip,
} from 'antd';
import {
  SearchOutlined, ReloadOutlined,
  EyeOutlined, EditOutlined, DeleteOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { getCandidates, updateCandidate, deleteCandidate } from '../api/candidates';
import type { Candidate, CandidateListResponse, CandidateUpdate } from '../types/candidate';
import { POSITION_TYPES, CANDIDATE_STATUSES } from '../types/candidate';
import { CLASSIFICATION_MAP } from '../types/resume';
import { useRole } from '../hooks/usePermission';
import CandidatePreviewDrawer from '../components/CandidatePreviewDrawer';
import { MetricCard, PageIntro, SectionHeader, Surface } from '../components/ProductShell';

const { Text, Title } = Typography;

export default function CandidateList() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<CandidateListResponse | null>(null);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [filters, setFilters] = useState({
    position_type: '',
    status: '',
    keyword: '',
  });

  // Edit modal
  const [editModalOpen, setEditModalOpen] = useState(false);
  const [editingCandidate, setEditingCandidate] = useState<Candidate | null>(null);
  const [editForm] = Form.useForm();
  const [updating, setUpdating] = useState(false);

  // Delete confirm
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [previewCandidate, setPreviewCandidate] = useState<Candidate | null>(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const result = await getCandidates({
        page,
        page_size: pageSize,
        ...filters,
      });
      setData(result);
    } catch {
      message.error('获取候选人列表失败');
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, filters]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleEdit = async (values: CandidateUpdate) => {
    if (!editingCandidate) return;
    setUpdating(true);
    try {
      await updateCandidate(editingCandidate.id, values);
      message.success('候选人信息已更新');
      setEditModalOpen(false);
      setEditingCandidate(null);
      fetchData();
    } catch {
      message.error('更新失败');
    } finally {
      setUpdating(false);
    }
  };

  const handleDelete = async (id: number) => {
    setDeletingId(id);
    try {
      await deleteCandidate(id);
      message.success('候选人已删除');
      fetchData();
    } catch {
      message.error('删除失败');
    } finally {
      setDeletingId(null);
    }
  };

  const openEditModal = (candidate: Candidate) => {
    setEditingCandidate(candidate);
    editForm.setFieldsValue(candidate);
    setEditModalOpen(true);
  };

  const columns: ColumnsType<Candidate> = [
    {
      title: '姓名',
      dataIndex: 'name',
      key: 'name',
      width: 100,
      render: (name: string, record) => (
        <div>
          <a onClick={() => setPreviewCandidate(record)} style={{ fontWeight: 700 }}>
            {name}
          </a>
          <div>
            <Text type="secondary" style={{ fontSize: 12 }}>
              {record.email || record.current_company || '候选人档案'}
            </Text>
          </div>
        </div>
      ),
    },
    {
      title: '手机号',
      dataIndex: 'phone',
      key: 'phone',
      width: 120,
    },
    {
      title: '岗位类型',
      dataIndex: 'position_type',
      key: 'position_type',
      width: 90,
      render: (v: string) => {
        const t = POSITION_TYPES.find((p) => p.value === v);
        return t?.label || v || '-';
      },
    },
    {
      title: '当前状态',
      dataIndex: 'status',
      key: 'status',
      width: 110,
      render: (status: string) => {
        const cfg = CANDIDATE_STATUSES[status];
        return cfg ? <Tag color={cfg.color}>{cfg.label}</Tag> : <Tag>{status}</Tag>;
      },
    },
    {
      title: '简历结论',
      dataIndex: 'classification',
      key: 'classification',
      width: 90,
      render: (v: string) => {
        if (!v) return <Text type="secondary">-</Text>;
        const cfg = CLASSIFICATION_MAP[v];
        return cfg ? <Tag color={cfg.color}>{cfg.label}</Tag> : <Tag>{v}</Tag>;
      },
    },
    {
      title: '综合评分',
      key: 'score',
      width: 90,
      render: (_, record) => {
        if (!record.total_score) return <Text type="secondary">-</Text>;
        return (
          <Text style={{
            fontWeight: 700,
            color: record.total_score >= 80 ? 'var(--color-primary)'
              : record.total_score >= 60 ? '#faad14' : '#ff4d4f',
          }}>
            {record.total_score}
          </Text>
        );
      },
    },
    {
      title: '更新时间',
      dataIndex: 'updated_at',
      key: 'updated_at',
      width: 160,
      render: (v: string) => new Date(v).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'action',
      width: 150,
      fixed: 'right',
      render: (_, record) => (
        <Space size={4} className="table-action-buttons">
          <Tooltip title="进入详情">
            <Button
              type="text"
              size="small"
              icon={<EyeOutlined />}
              onClick={() => navigate(`/candidates/${record.id}`)}
            />
          </Tooltip>
          <Tooltip title="预览材料">
            <Button
              type="text"
              size="small"
              icon={<SearchOutlined />}
              onClick={() => setPreviewCandidate(record)}
            />
          </Tooltip>
          <Tooltip title="编辑候选人">
            <Button
              type="text"
              size="small"
              icon={<EditOutlined />}
              onClick={() => openEditModal(record)}
            />
          </Tooltip>
          <Popconfirm
            title="确认删除"
            description={`确定要删除候选人"${record.name}"吗？相关简历和面试数据也将被删除。`}
            okText="删除"
            okButtonProps={{ danger: true, loading: deletingId === record.id }}
            cancelText="取消"
            onConfirm={() => handleDelete(record.id)}
          >
            <Tooltip title="删除">
              <Button
                danger
                type="text"
                size="small"
                icon={<DeleteOutlined />}
              />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const items = data?.items || [];
  const totalCandidates = data?.total || 0;
  const scoredCount = items.filter((item) => item.total_score != null).length;
  const recommendedCount = items.filter((item) => item.classification === '白名单' || (item.total_score ?? 0) >= 80).length;
  const activeCount = items.filter((item) => !['rejected', 'archived'].includes(item.status)).length;

  const isHr = useRole('hr');
  const isTeamLeader = useRole('team_leader');
  const scopeHint = isHr
    ? '当前仅显示您创建的候选人'
    : isTeamLeader
      ? '当前显示本部门全部候选人'
      : null;

  return (
    <div>
      <PageIntro
        eyebrow="Assessment Console"
        title="候选人管理"
        description="集中筛选、预览和进入候选人评估档案，减少在列表与详情之间来回跳转。"
        actions={<Button icon={<ReloadOutlined />} onClick={fetchData}>刷新数据</Button>}
      />

      {scopeHint && (
        <Alert
          message={scopeHint}
          type="info"
          showIcon
          closable
          style={{ marginBottom: 16 }}
        />
      )}

      <div className="metric-grid">
        <MetricCard label="候选人总数" value={totalCandidates} hint="当前筛选结果" />
        <MetricCard label="已评分" value={scoredCount} hint="本页可见记录" />
        <MetricCard label="推荐倾向" value={recommendedCount} hint="白名单或高分候选人" />
        <MetricCard label="活跃流程" value={activeCount} hint="未归档候选人" />
      </div>

      <Surface className="filter-console">
        <SectionHeader
          title="筛选"
          description="按岗位、状态和关键词快速缩小评估范围。"
          actions={<Button icon={<ReloadOutlined />} onClick={fetchData}>刷新</Button>}
        />
        <Row gutter={[12, 12]} align="middle">
          <Col xs={24} sm={8} md={6}>
            <Select
              allowClear
              placeholder="岗位类型"
              style={{ width: '100%' }}
              value={filters.position_type || undefined}
              onChange={(v) => { setFilters(f => ({ ...f, position_type: v || '' })); setPage(1); }}
              options={POSITION_TYPES.map(p => ({ label: p.label, value: p.value }))}
            />
          </Col>
          <Col xs={24} sm={8} md={6}>
            <Select
              allowClear
              placeholder="候选人状态"
              style={{ width: '100%' }}
              value={filters.status || undefined}
              onChange={(v) => { setFilters(f => ({ ...f, status: v || '' })); setPage(1); }}
              options={Object.entries(CANDIDATE_STATUSES).map(([k, v]) => ({
                label: v.label, value: k,
              }))}
            />
          </Col>
          <Col xs={24} md={10}>
            <Input
              placeholder="搜索姓名 / 手机号 / 公司"
              prefix={<SearchOutlined />}
              value={filters.keyword}
              onChange={(e) => { setFilters(f => ({ ...f, keyword: e.target.value })); setPage(1); }}
              allowClear
            />
          </Col>
        </Row>
      </Surface>

      <Surface className="table-console">
        <SectionHeader
          title="评估队列"
          description="点击姓名或预览可在右侧快速查看候选人材料。"
        />
        <Table
          columns={columns}
          dataSource={data?.items || []}
          rowKey="id"
          loading={loading}
          pagination={{
            current: page,
            pageSize,
            total: data?.total || 0,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 位候选人`,
            onChange: (p, ps) => { setPage(p); setPageSize(ps); },
          }}
          scroll={{ x: 980 }}
        />
      </Surface>

      <CandidatePreviewDrawer
        candidate={previewCandidate}
        open={!!previewCandidate}
        onClose={() => setPreviewCandidate(null)}
      />

      {/* Edit Modal */}
      <Modal
        title="编辑候选人信息"
        open={editModalOpen}
        onCancel={() => { setEditModalOpen(false); setEditingCandidate(null); }}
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
            <Button style={{ marginRight: 8 }} onClick={() => { setEditModalOpen(false); setEditingCandidate(null); }}>取消</Button>
            <Button type="primary" htmlType="submit" loading={updating}>保存修改</Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
