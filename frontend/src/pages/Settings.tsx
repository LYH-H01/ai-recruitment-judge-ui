import { useState } from 'react';
import {
  Card, Form, Input, Button, Typography, message, Divider, Space, Tag, Descriptions,
} from 'antd';
import { SafetyCertificateOutlined, ApiOutlined, InfoCircleOutlined } from '@ant-design/icons';

const { Title, Text, Paragraph } = Typography;

export default function Settings() {
  const [saving, setSaving] = useState(false);
  const [form] = Form.useForm();

  const handleSave = async (values: any) => {
    setSaving(true);
    try {
      // In MVP, settings are stored locally for now
      localStorage.setItem('qwenpaw_base_url', values.qwenpaw_base_url || '');
      message.success('设置已保存');
    } catch {
      message.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <Title level={4} style={{ margin: 0 }}>系统设置</Title>
        <Text type="secondary">管理系统配置和AI服务连接</Text>
      </div>

      <div style={{ maxWidth: 720 }}>
        <Card
          size="small"
          style={{ marginBottom: 16 }}
          title={
            <Space>
              <ApiOutlined />
              <span>AI 服务配置</span>
            </Space>
          }
        >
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
            <Form.Item
              name="qwenpaw_api_key"
              label="API Key（可选）"
            >
              <Input.Password placeholder="如有鉴权请填写" />
            </Form.Item>
            <Form.Item>
              <Button type="primary" htmlType="submit" loading={saving}>
                保存设置
              </Button>
            </Form.Item>
          </Form>
        </Card>

        <Card
          size="small"
          style={{ marginBottom: 16 }}
          title={
            <Space>
              <SafetyCertificateOutlined />
              <span>系统信息</span>
            </Space>
          }
        >
          <Descriptions column={1} size="small" bordered
            labelStyle={{ fontWeight: 500, color: 'var(--color-text-secondary)', fontSize: 13, background: '#f8f9fc', width: 140 }}
            contentStyle={{ fontSize: 13 }}
          >
            <Descriptions.Item label="系统名称">AI招聘审美官档案系统</Descriptions.Item>
            <Descriptions.Item label="版本号">v0.1.0 (MVP)</Descriptions.Item>
            <Descriptions.Item label="技术栈">FastAPI + PostgreSQL + React + Ant Design</Descriptions.Item>
            <Descriptions.Item label="AI 引擎">qwenpaw AI审美官</Descriptions.Item>
          </Descriptions>
        </Card>

        <Card
          size="small"
          title={
            <Space>
              <InfoCircleOutlined />
              <span>关于系统</span>
            </Space>
          }
        >
          <Paragraph style={{ fontSize: 13, color: 'var(--color-text-secondary)', margin: 0 }}>
            AI招聘审美官档案系统是一个企业级候选人评价管理平台。系统通过接入 qwenpaw AI 审美官智能体，
            实现简历自动筛选、面试智能评价、对话式修正等功能，并提供完整的候选人档案管理和版本追溯能力。
          </Paragraph>
          <Divider style={{ margin: '12px 0' }} />
          <Text type="secondary" style={{ fontSize: 12 }}>
            © {new Date().getFullYear()} AI审美官团队 · 保留所有权利
          </Text>
        </Card>
      </div>
    </div>
  );
}
