import { useState, useMemo } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { Layout, Menu, Button, theme, Dropdown, Typography, Tag } from 'antd';
import {
  TeamOutlined,
  SettingOutlined,
  LogoutOutlined,
  UserOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  SafetyCertificateOutlined,
  DashboardOutlined,
  ToolOutlined,
} from '@ant-design/icons';
import { useAuthStore } from '../stores/authStore';

const { Header, Sider, Content } = Layout;

const ROLE_BADGE: Record<string, { color: string; label: string }> = {
  superadmin: { color: 'gold', label: '超级管理员' },
  team_leader: { color: 'blue', label: '组长' },
  hr: { color: 'green', label: 'HR' },
};

export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const logout = useAuthStore((s) => s.logout);
  const user = useAuthStore((s) => s.user);
  const { token } = theme.useToken();

  const menuItems = useMemo(() => {
    const items = [
      {
        key: '/workspace',
        icon: <DashboardOutlined />,
        label: '工作台',
      },
      {
        key: '/candidates',
        icon: <TeamOutlined />,
        label: '候选人',
      },
      {
        key: '/skills',
        icon: <ToolOutlined />,
        label: 'Skill管理',
      },
    ];

    // 仅 superadmin / team_leader 显示系统设置
    if (user?.role === 'superadmin' || user?.role === 'team_leader') {
      items.push({
        key: '/settings',
        icon: <SettingOutlined />,
        label: '系统设置',
      });
    }

    return items;
  }, [user?.role]);

  const selectedKey = '/' + location.pathname.split('/').filter(Boolean).slice(0, 1).join('/');

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const badge = user ? ROLE_BADGE[user.role] : ROLE_BADGE.hr;

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        trigger={null}
        collapsible
        collapsed={collapsed}
        width={220}
        collapsedWidth={64}
        style={{
          borderRight: '1px solid var(--color-border)',
          boxShadow: '6px 0 28px rgba(37,99,235,0.06)',
        }}
      >
        <div
          style={{
            height: 64,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: collapsed ? 0 : 10,
            borderBottom: '1px solid var(--color-border)',
            cursor: 'pointer',
            padding: collapsed ? 0 : '0 16px',
          }}
          onClick={() => navigate('/')}
        >
          <SafetyCertificateOutlined style={{ fontSize: 26, color: 'var(--color-primary)' }} />
          {!collapsed && (
            <Typography.Text style={{ color: 'var(--color-text)', fontSize: 16, fontWeight: 700, whiteSpace: 'nowrap' }}>
              AI审美官
            </Typography.Text>
          )}
        </div>

        <Menu
          theme="light"
          mode="inline"
          selectedKeys={[selectedKey]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ borderRight: 'none', marginTop: 4 }}
        />
      </Sider>

      <Layout>
        <Header
          style={{
            padding: '0 24px',
            background: token.colorBgContainer,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            borderBottom: '1px solid var(--color-border)',
            height: 56,
            boxShadow: '0 1px 14px rgba(37,99,235,0.05)',
          }}
        >
          <Button
            type="text"
            icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            onClick={() => setCollapsed(!collapsed)}
            style={{ fontSize: 16, width: 36, height: 36 }}
          />

          <Dropdown
            menu={{
              items: [
                {
                  key: 'profile',
                  icon: <UserOutlined />,
                  label: (
                    <div>
                      <div>{user?.display_name || user?.username}</div>
                      <div style={{ fontSize: 12, color: 'var(--color-text-light)' }}>
                        {user?.department || ''} · {badge.label}
                      </div>
                    </div>
                  ),
                },
                { type: 'divider' },
                { key: 'logout', icon: <LogoutOutlined />, label: '退出登录', danger: true },
              ],
              onClick: ({ key }) => key === 'logout' && handleLogout(),
            }}
          >
            <Button type="text" style={{ display: 'flex', alignItems: 'center', gap: 6, height: 36 }}>
              <UserOutlined style={{ fontSize: 15 }} />
              <span style={{ fontSize: 13, color: 'var(--color-text-secondary)' }}>
                {user?.display_name || user?.username || '加载中...'}
              </span>
              <Tag color={badge.color} style={{ marginLeft: 4, fontSize: 11, lineHeight: '18px' }}>
                {badge.label}
              </Tag>
            </Button>
          </Dropdown>
        </Header>

        <Content style={{ overflow: 'auto' }}>
          <div className="page-container fade-in">
            <Outlet />
          </div>
        </Content>
      </Layout>
    </Layout>
  );
}
