import { useState } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { Layout, Menu, Button, theme, Dropdown, Typography } from 'antd';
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

export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const logout = useAuthStore((s) => s.logout);
  const { token } = theme.useToken();

  const menuItems = [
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
    {
      key: '/settings',
      icon: <SettingOutlined />,
      label: '系统设置',
    },
  ];

  const selectedKey = '/' + location.pathname.split('/').filter(Boolean).slice(0, 1).join('/');

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        trigger={null}
        collapsible
        collapsed={collapsed}
        width={220}
        collapsedWidth={64}
        style={{
          borderRight: '1px solid rgba(255,255,255,0.06)',
          boxShadow: '2px 0 8px rgba(0,0,0,0.15)',
        }}
      >
        <div
          style={{
            height: 64,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: collapsed ? 0 : 10,
            borderBottom: '1px solid rgba(255,255,255,0.06)',
            cursor: 'pointer',
            padding: collapsed ? 0 : '0 16px',
          }}
          onClick={() => navigate('/')}
        >
          <SafetyCertificateOutlined style={{ fontSize: 26, color: '#f0b429' }} />
          {!collapsed && (
            <Typography.Text style={{ color: '#fff', fontSize: 16, fontWeight: 700, whiteSpace: 'nowrap' }}>
              AI审美官
            </Typography.Text>
          )}
        </div>

        <Menu
          theme="dark"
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
            boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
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
                { key: 'profile', icon: <UserOutlined />, label: '个人信息' },
                { type: 'divider' },
                { key: 'logout', icon: <LogoutOutlined />, label: '退出登录', danger: true },
              ],
              onClick: ({ key }) => key === 'logout' && handleLogout(),
            }}
          >
            <Button type="text" style={{ display: 'flex', alignItems: 'center', gap: 6, height: 36 }}>
              <UserOutlined style={{ fontSize: 15 }} />
              <span style={{ fontSize: 13, color: 'var(--color-text-secondary)' }}>HR用户</span>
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
