import { useState } from 'react';
import { useNavigate, Navigate } from 'react-router-dom';
import { Form, Input, Button, Card, Typography, Space, App } from 'antd';
import {
  UserOutlined,
  LockOutlined,
  FileSearchOutlined,
  ExperimentOutlined,
  BarChartOutlined,
} from '@ant-design/icons';
import { useAuthStore } from '../stores/authStore';
import BrandMark from '../components/BrandMark';

const { Title, Text } = Typography;

export default function LoginPage() {
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const login = useAuthStore((s) => s.login);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const { message } = App.useApp();

  if (isAuthenticated) {
    return <Navigate to="/candidates" replace />;
  }

  const handleSubmit = async (values: { username: string; password: string }) => {
    setLoading(true);
    try {
      await login(values.username, values.password);
      message.success('登录成功');
      navigate('/candidates');
    } catch {
      message.error('用户名或密码错误');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-shell">
      <section className="login-panel">
        <div className="login-panel__brand">
          <BrandMark size="lg" />
          <div>
            <Title level={3} style={{ margin: 0 }}>AI审美官</Title>
            <Text type="secondary">候选人评估与档案工作台</Text>
          </div>
        </div>

        <div className="login-panel__copy">
          <Text className="product-eyebrow">Recruitment Intelligence</Text>
          <Title level={1}>让简历、面试和 AI 报告在同一套视图里清晰流动</Title>
          <Text>
            面向 HR 和团队负责人，集中管理候选人材料、结构化评分和评估报告。
          </Text>
        </div>

        <div className="login-feature-grid">
          <div className="login-feature">
            <FileSearchOutlined />
            <span>简历筛选</span>
          </div>
          <div className="login-feature">
            <ExperimentOutlined />
            <span>面试评价</span>
          </div>
          <div className="login-feature">
            <BarChartOutlined />
            <span>评分洞察</span>
          </div>
        </div>
      </section>

      <Card
        className="login-card"
        style={{
          width: 400,
        }}
        styles={{ body: { padding: '40px 36px 32px' } }}
      >
        <div style={{ textAlign: 'center', marginBottom: 32 }}>
          <div className="login-card__icon">
            <BrandMark size="md" />
          </div>
          <Title level={3} style={{ margin: 0, fontWeight: 760 }}>欢迎回来</Title>
          <Text type="secondary" style={{ fontSize: 13 }}>登录后进入候选人评估工作台</Text>
        </div>

        <Form
          onFinish={handleSubmit}
          layout="vertical"
          size="large"
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: '请输入用户名' }]}
          >
            <Input
              prefix={<UserOutlined style={{ color: 'var(--color-text-light)' }} />}
              placeholder="用户名"
              style={{ height: 42, borderRadius: 8 }}
            />
          </Form.Item>
          <Form.Item
            name="password"
            rules={[{ required: true, message: '请输入密码' }]}
          >
            <Input.Password
              prefix={<LockOutlined style={{ color: 'var(--color-text-light)' }} />}
              placeholder="密码"
              style={{ height: 42, borderRadius: 8 }}
            />
          </Form.Item>
          <Form.Item style={{ marginBottom: 0 }}>
            <Button
              type="primary"
              htmlType="submit"
              loading={loading}
              block
              style={{
                height: 42,
                borderRadius: 8,
                fontSize: 15,
                fontWeight: 600,
                border: 'none',
              }}
            >
              登 录
            </Button>
          </Form.Item>
        </Form>

        <div style={{ textAlign: 'center', marginTop: 20 }}>
          <Text type="secondary" style={{ fontSize: 12 }}>
            默认账号: admin / admin123
          </Text>
        </div>
      </Card>
    </div>
  );
}
