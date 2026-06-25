import { useState, useEffect, useCallback } from 'react';
import {
  Card, Form, Input, Button, Typography, message, Divider, Space, Tag,
  Descriptions, Modal, Table, Select, Switch, Popconfirm,
} from 'antd';
import {
  SafetyCertificateOutlined, ApiOutlined, InfoCircleOutlined,
  UserAddOutlined, TeamOutlined,
} from '@ant-design/icons';
import { useAuthStore } from '../stores/authStore';
import apiClient from '../api/client';
import { MetricCard, PageIntro, SectionHeader, Surface } from '../components/ProductShell';

const { Title, Text, Paragraph } = Typography;

const DEPARTMENT_OPTIONS = ['销售', '交付', '研发'];
const ROLE_OPTIONS = [
  { value: 'hr', label: 'HR' },
  { value: 'team_leader', label: '组长' },
];

interface UserRecord {
  id: number;
  username: string;
  display_name: string;
  role: string;
  department: string;
  leader_id: number | null;
  is_active: boolean;
}

export default function Settings() {
  const [saving, setSaving] = useState(false);
  const [form] = Form.useForm();
  const user = useAuthStore((s) => s.user);

  // 用户管理
  const [users, setUsers] = useState<UserRecord[]>([]);
  const [loadingUsers, setLoadingUsers] = useState(false);
  const [showUserModal, setShowUserModal] = useState(false);
  const [creatingUser, setCreatingUser] = useState(false);
  const [userForm] = Form.useForm();

  const fetchUsers = useCallback(async () => {
    setLoadingUsers(true);
    try {
      const { data } = await apiClient.get('/auth/users');
      setUsers(data);
    } catch {
      // 无权限时不报错
    } finally {
      setLoadingUsers(false);
    }
  }, []);

  useEffect(() => {
    if (user?.role === 'superadmin' || user?.role === 'team_leader') {
      fetchUsers();
    }
  }, [user?.role, fetchUsers]);

  const handleSave = async (values: any) => {
    setSaving(true);
    try {
      localStorage.setItem('qwenpaw_base_url', values.qwenpaw_base_url || '');
      message.success('设置已保存');
    } catch {
      message.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  const handleCreateUser = async (values: any) => {
    setCreatingUser(true);
    try {
      await apiClient.post('/auth/users', values);
      message.success(`用户 ${values.username} 创建成功`);
      setShowUserModal(false);
      userForm.resetFields();
      fetchUsers();
    } catch (err: any) {
      message.error(err.response?.data?.detail || '创建失败');
    } finally {
      setCreatingUser(false);
    }
  };

  const handleToggleUser = async (record: UserRecord, active: boolean) => {
    try {
      await apiClient.patch(`/auth/users/${record.id}`, { is_active: active });
      message.success(active ? '已启用' : '已禁用');
      fetchUsers();
    } catch {
      message.error('操作失败');
    }
  };

  const userColumns = [
    {
      title: '用户名', dataIndex: 'username', key: 'username', width: 120,
    },
    {
      title: '姓名', dataIndex: 'display_name', key: 'display_name', width: 120,
    },
    {
      title: '角色', dataIndex: 'role', key: 'role', width: 100,
      render: (role: string) => {
        const map: Record<string, { color: string; label: string }> = {
          superadmin: { color: 'gold', label: '超级管理员' },
          team_leader: { color: 'blue', label: '组长' },
          hr: { color: 'green', label: 'HR' },
        };
        const info = map[role] || { color: 'default', label: role };
        return <Tag color={info.color}>{info.label}</Tag>;
      },
    },
    {
      title: '部门', dataIndex: 'department', key: 'department', width: 100,
    },
    {
      title: '状态', dataIndex: 'is_active', key: 'is_active', width: 80,
      render: (active: boolean) => active
        ? <Tag color="success">启用</Tag>
        : <Tag color="error">禁用</Tag>,
    },
    ...(user?.role === 'superadmin' ? [{
      title: '操作', key: 'action', width: 100,
      render: (_: any, record: UserRecord) => (
        <Popconfirm
          title={record.is_active ? '禁用该用户？' : '启用该用户？'}
          onConfirm={() => handleToggleUser(record, !record.is_active)}
        >
          <Button type="link" size="small">
            {record.is_active ? '禁用' : '启用'}
          </Button>
        </Popconfirm>
      ),
    }] : []),
  ];

  return (
    <div>
      <PageIntro
        eyebrow="System Console"
        title="系统设置"
        description="管理团队账号、AI 服务连接和系统运行信息。"
        actions={
          (user?.role === 'superadmin' || user?.role === 'team_leader') ? (
            <Button type="primary" icon={<UserAddOutlined />} onClick={() => setShowUserModal(true)}>
              创建用户
            </Button>
          ) : null
        }
      />

      <div className="metric-grid">
        <MetricCard label="账号数量" value={users.length} hint="当前可见用户" />
        <MetricCard label="启用账号" value={users.filter((item) => item.is_active).length} hint="可登录系统" />
        <MetricCard label="当前角色" value={<span style={{ fontSize: 22 }}>{user?.role || '-'}</span>} hint={user?.department || '未设置部门'} />
        <MetricCard label="AI 服务" value={<span style={{ fontSize: 22 }}>qwenpaw</span>} hint="评估引擎" />
      </div>

      <div className="settings-grid">
        {/* 用户管理 */}
        {user?.role === 'superadmin' && (
          <Surface className="settings-grid__wide">
            <SectionHeader
              title="用户管理"
              description="创建 HR 和组长账号，控制账号启用状态。"
              actions={<TeamOutlined style={{ color: 'var(--color-primary)', fontSize: 18 }} />}
            />
            <Table
              dataSource={users}
              columns={userColumns}
              rowKey="id"
              loading={loadingUsers}
              size="small"
              pagination={false}
            />
          </Surface>
        )}

        {/* team_leader 也可以看到自己的HR */}
        {user?.role === 'team_leader' && (
          <Surface className="settings-grid__wide">
            <SectionHeader
              title="本部门 HR 账号"
              description="查看并创建当前部门的 HR 账号。"
              actions={<TeamOutlined style={{ color: 'var(--color-primary)', fontSize: 18 }} />}
            />
            <Table
              dataSource={users}
              columns={userColumns.filter(c => c.key !== 'action')}
              rowKey="id"
              loading={loadingUsers}
              size="small"
              pagination={false}
            />
          </Surface>
        )}

        {/* AI 服务配置 */}
        <Surface>
          <SectionHeader
            title="AI 服务配置"
            description="设置 qwenpaw 服务地址和可选鉴权。"
            actions={<ApiOutlined style={{ color: 'var(--color-primary)', fontSize: 18 }} />}
          />
          <Form
            form={form}
            layout="vertical"
            onFinish={handleSave}
            initialValues={{
              qwenpaw_base_url: localStorage.getItem('qwenpaw_base_url') || 'http://172.16.105.103:8088',
            }}
          >
            <Form.Item
              name="qwenpaw_base_url"
              label="qwenpaw 服务地址"
              rules={[{ required: true, message: '请输入服务地址' }]}
            >
              <Input placeholder="http://172.16.105.103:8088" />
            </Form.Item>
            <Form.Item name="qwenpaw_api_key" label="API Key（可选）">
              <Input.Password placeholder="如有鉴权请填写" />
            </Form.Item>
            <Form.Item>
              <Button type="primary" htmlType="submit" loading={saving}>
                保存设置
              </Button>
            </Form.Item>
          </Form>
        </Surface>

        {/* 系统信息 */}
        <Surface>
          <SectionHeader
            title="系统信息"
            description="当前系统版本、技术栈和 AI 引擎。"
            actions={<SafetyCertificateOutlined style={{ color: 'var(--color-primary)', fontSize: 18 }} />}
          />
          <Descriptions column={1} size="small" bordered
            styles={{ label: { fontWeight: 500, color: 'var(--color-text-secondary)', fontSize: 13, background: '#f4f8ff', width: 140 }, content: { fontSize: 13 } }}
          >
            <Descriptions.Item label="系统名称">AI招聘审美官档案系统</Descriptions.Item>
            <Descriptions.Item label="版本号">v0.1.0 (MVP)</Descriptions.Item>
            <Descriptions.Item label="技术栈">FastAPI + PostgreSQL + React + Ant Design</Descriptions.Item>
            <Descriptions.Item label="AI 引擎">qwenpaw AI审美官</Descriptions.Item>
          </Descriptions>
        </Surface>

        {/* 关于 */}
        <Surface className="settings-grid__wide">
          <SectionHeader
            title="关于系统"
            description="产品定位与版权信息。"
            actions={<InfoCircleOutlined style={{ color: 'var(--color-primary)', fontSize: 18 }} />}
          />
          <Paragraph style={{ fontSize: 13, color: 'var(--color-text-secondary)', margin: 0 }}>
            AI招聘审美官档案系统是一个企业级候选人评价管理平台。系统通过接入 qwenpaw AI 审美官智能体，
            实现简历自动筛选、面试智能评价、对话式修正等功能，并提供完整的候选人档案管理和版本追溯能力。
          </Paragraph>
          <Divider style={{ margin: '12px 0' }} />
          <Text type="secondary" style={{ fontSize: 12 }}>
            &copy; {new Date().getFullYear()} AI审美官团队 · 保留所有权利
          </Text>
        </Surface>
      </div>

      {/* 创建用户弹窗 */}
      <Modal
        title="创建新用户"
        open={showUserModal}
        onCancel={() => setShowUserModal(false)}
        footer={null}
        destroyOnHidden
        width={480}
      >
        <Form
          form={userForm}
          layout="vertical"
          onFinish={handleCreateUser}
          initialValues={{ role: 'hr', display_name: '' }}
        >
          <Form.Item
            name="username"
            label="用户名"
            rules={[{ required: true, message: '请输入用户名' }]}
          >
            <Input placeholder="登录用账号" />
          </Form.Item>
          <Form.Item
            name="password"
            label="密码"
            rules={[{ required: true, min: 6, message: '密码至少6位' }]}
          >
            <Input.Password placeholder="设置密码" />
          </Form.Item>
          <Form.Item name="display_name" label="显示名称">
            <Input placeholder="选填，默认为用户名" />
          </Form.Item>

          {/* superadmin 可以选角色 */}
          {user?.role === 'superadmin' && (
            <Form.Item name="role" label="角色" rules={[{ required: true }]}>
              <Select options={ROLE_OPTIONS} />
            </Form.Item>
          )}

          <Form.Item
            name="department"
            label="所属部门"
            rules={[{ required: true, message: '请选择部门' }]}
          >
            <Select options={DEPARTMENT_OPTIONS.map(d => ({ value: d, label: d }))} />
          </Form.Item>

          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Space>
              <Button onClick={() => setShowUserModal(false)}>取消</Button>
              <Button type="primary" htmlType="submit" loading={creatingUser}>
                创建
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
