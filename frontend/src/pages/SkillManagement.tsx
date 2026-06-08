import { Card, Typography, Empty } from 'antd';
import { ToolOutlined } from '@ant-design/icons';

const { Title, Text } = Typography;

export default function SkillManagement() {
  return (
    <div>
      <div className="page-header">
        <Title level={4} style={{ margin: 0 }}>Skill 管理</Title>
        <Text type="secondary">管理AI面试评价的技能定义与配置</Text>
      </div>
      <Card style={{ textAlign: 'center', padding: '60px 0' }}>
        <Empty
          image={<ToolOutlined style={{ fontSize: 64, color: '#d9d9d9' }} />}
          description={
            <div style={{ marginTop: 16 }}>
              <Text type="secondary" style={{ fontSize: 15 }}>Skill 管理模块正在开发中</Text>
              <div style={{ marginTop: 8 }}>
                <Text type="secondary">此模块将用于配置 AI 评价维度、评分规则和面试技能模板</Text>
              </div>
            </div>
          }
        />
      </Card>
    </div>
  );
}
