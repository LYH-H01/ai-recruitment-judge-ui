import { useState, useEffect, useMemo } from 'react';
import {
  Card, Typography, Input, Button, message, Spin, Empty, Tag,
  Tree, Tooltip, Tabs, Flex, Alert,
} from 'antd';
import {
  ToolOutlined, FolderOutlined, FileOutlined, SearchOutlined,
  SaveOutlined, ReloadOutlined, CodeOutlined, ReadOutlined,
  FolderOpenOutlined, EditOutlined,
  CheckCircleOutlined, StopOutlined,
} from '@ant-design/icons';
import type { DataNode } from 'antd/es/tree';
import {
  getSkills,
  saveSkill,
  parseScriptsToTree,
  type Skill,
  type SkillFile,
  type SkillPositionType,
} from '../api/skills';
import { MOCK_SKILLS } from '../api/skillTestData';

const { Title, Text } = Typography;
const { TextArea } = Input;

const POSITION_OPTIONS: Array<{ label: string; value: SkillPositionType; agentId: string }> = [
  { label: '销售', value: 'sales', agentId: 'AI-ZUSAez' },
  { label: '交付', value: 'delivery', agentId: 'AI-FwsvT4' },
  { label: '研发', value: 'development', agentId: 'AI-oq8ygz' },
];

/* ---------- helpers ---------- */

/** Extract frontmatter description from skill content */
function getSkillDescription(content: string): string {
  const match = content.match(/^---\s*\n([\s\S]*?)\n---/);
  if (!match) return '';
  const fm = match[1];
  const descMatch = fm.match(/description:\s*(.+)/);
  return descMatch ? descMatch[1].trim() : '';
}

/** Convert SkillFile tree to Ant Design Tree DataNode array */
function filesToTreeNodes(files: SkillFile[]): DataNode[] {
  return files.map((f) => ({
    key: f.path,
    title: f.name,
    icon: f.type === 'folder'
      ? <FolderOutlined style={{ color: '#f0b429' }} />
      : <FileOutlined style={{ color: '#6b7280' }} />,
    isLeaf: f.type === 'file',
    selectable: f.type === 'file',
    children: f.children ? filesToTreeNodes(f.children) : undefined,
  }));
}

/**
 * Try to match a tree node's file path to show relevant content.
 * We only have the full `content` (skill.md equivalent) from the API.
 */
function getFileLabelByPath(path: string): string {
  const name = path.split('/').pop() || path;
  if (name === 'skill.md' || name.endsWith('.md')) return 'Markdown';
  if (name.endsWith('.py')) return 'Python';
  if (name.endsWith('.json')) return 'JSON';
  if (name.endsWith('.yaml') || name.endsWith('.yml')) return 'YAML';
  if (name.endsWith('.sh')) return 'Shell';
  return 'File';
}

/* ---------- component ---------- */

export default function SkillManagement() {
  const [skills, setSkills] = useState<Skill[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [search, setSearch] = useState('');
  const [selectedPosition, setSelectedPosition] = useState<SkillPositionType>('sales');
  const [activeAgentId, setActiveAgentId] = useState('AI-ZUSAez');
  const [selectedSkill, setSelectedSkill] = useState<Skill | null>(null);
  const [expandedSkills, setExpandedSkills] = useState<Set<string>>(new Set());
  const [selectedFilePath, setSelectedFilePath] = useState<string | null>(null);
  const [editedFiles, setEditedFiles] = useState<Record<string, string>>({});
  const [activeTab, setActiveTab] = useState<'edit' | 'preview'>('edit');

  /** Content of the currently selected file (or SKILL.md if none selected) */
  const currentFileKey = selectedFilePath ?? 'SKILL.md';
  const currentContent = editedFiles[currentFileKey] ?? '';
  const isMainFile = currentFileKey === 'SKILL.md';

  /* ---- fetch ---- */
  const fetchSkills = async () => {
    setLoading(true);
    try {
      const data = await getSkills(selectedPosition);
      setActiveAgentId(data.agent_id);
      setSkills(data.skills);
    } catch (err: any) {
      message.error(err?.response?.data?.detail || '获取技能列表失败，展示测试技能');
      // Fallback: show only mock skills when API is unavailable
      setSkills(MOCK_SKILLS);
      setActiveAgentId(POSITION_OPTIONS.find((p) => p.value === selectedPosition)?.agentId || '');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setSelectedSkill(null);
    setSelectedFilePath(null);
    setEditedFiles({});
    fetchSkills();
  }, [selectedPosition]);

  /* ---- filtered ---- */
  const filteredSkills = useMemo(() => {
    if (!search.trim()) return skills;
    const q = search.toLowerCase();
    return skills.filter((s) => s.name.toLowerCase().includes(q));
  }, [skills, search]);

  /* ---- select skill ---- */
  const handleSelectSkill = (skill: Skill) => {
    setSelectedSkill(skill);
    // Initialize all file contents: SKILL.md from `content`, others from `fileContents`
    const allFiles: Record<string, string> = {
      'SKILL.md': skill.content,
      ...(skill.fileContents ?? {}),
    };
    setEditedFiles(allFiles);
    setSelectedFilePath(null);
    setActiveTab('edit');
    // Auto-expand this skill in the tree
    setExpandedSkills((prev) => new Set(prev).add(skill.name));
  };

  /* ---- tree file click ---- */
  const handleFileSelect = (nodeKey: string, _info: any) => {
    setSelectedFilePath(nodeKey);
  };

  /* ---- save ---- */
  const handleSave = async () => {
    if (!selectedSkill) return;
    const mainContent = editedFiles['SKILL.md'];
    if (!mainContent) {
      message.warning('没有可保存的 SKILL.md 内容');
      return;
    }
    setSaving(true);
    try {
      const result = await saveSkill(selectedPosition, selectedSkill.name, mainContent);
      if (result.created || result.updated) {
        message.success(`技能「${selectedSkill.name}」已保存`);
        // Refresh skills list to get updated data
        await fetchSkills();
        // Update local selection with saved main content
        setSelectedSkill((prev) => prev ? { ...prev, content: mainContent } : null);
      }
    } catch (err: any) {
      message.error(err?.response?.data?.detail || '保存失败');
    } finally {
      setSaving(false);
    }
  };

  /* ---- reset ---- */
  const handleReset = () => {
    if (selectedSkill) {
      const allFiles: Record<string, string> = {
        'SKILL.md': selectedSkill.content,
        ...(selectedSkill.fileContents ?? {}),
      };
      setEditedFiles(allFiles);
      message.info('已重置为原始内容');
    }
  };

  /* ---- tree data for selected skill ---- */
  const treeData = useMemo(() => {
    if (!selectedSkill) return [];
    const files = parseScriptsToTree(selectedSkill.scripts);
    return filesToTreeNodes(files);
  }, [selectedSkill]);

  /* ---- expanded keys for tree ---- */
  const expandedKeys = useMemo(() => {
    if (!selectedSkill) return [];
    const keys: string[] = [];
    const walk = (files: SkillFile[]) => {
      for (const f of files) {
        if (f.type === 'folder') {
          keys.push(f.path);
          if (f.children) walk(f.children);
        }
      }
    };
    const parsed = parseScriptsToTree(selectedSkill?.scripts);
    walk(parsed);
    return keys;
  }, [selectedSkill]);

  /* ---- render ---- */
  return (
    <div style={{ height: 'calc(100vh - 136px)', display: 'flex', flexDirection: 'column' }}>
      {/* page header */}
      <div className="page-header" style={{ marginBottom: 16, flexShrink: 0 }}>
        <Flex align="center" gap={12}>
          <Title level={4} style={{ margin: 0 }}>Skill 管理</Title>
          <Tag color="geekblue" style={{ margin: 0 }}>技能编辑器</Tag>
        </Flex>
        <Flex gap={8} align="center" style={{ marginTop: 12 }}>
          <Tag color="gold" style={{ margin: 0 }}>{activeAgentId}</Tag>
          {POSITION_OPTIONS.map((item) => (
            <Button
              key={item.value}
              size="small"
              type={selectedPosition === item.value ? 'primary' : 'default'}
              onClick={() => setSelectedPosition(item.value)}
            >
              {item.label}
            </Button>
          ))}
        </Flex>
        <Text type="secondary" style={{ fontSize: 13 }}>
          从 AI 服务加载自定义技能，支持查看技能文件结构和编辑技能内容
        </Text>
      </div>

      {/* main content */}
      <Flex gap={16} style={{ flex: 1, minHeight: 0 }}>
        {/* ===== LEFT: skill list + file tree ===== */}
        <Card
          size="small"
          style={{ width: 340, minWidth: 340, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}
          styles={{ body: { flex: 1, overflow: 'hidden', padding: 12, display: 'flex', flexDirection: 'column' } }}
        >
          <Flex vertical style={{ height: '100%' }}>
            {/* Search */}
            <Input
              size="small"
              placeholder="搜索技能..."
              prefix={<SearchOutlined style={{ color: '#9ca3af' }} />}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              allowClear
              style={{ marginBottom: 8 }}
            />

            {/* Toolbar */}
            <Flex justify="space-between" align="center" style={{ marginBottom: 8 }}>
              <Text type="secondary" style={{ fontSize: 12 }}>
                共 {filteredSkills.length} 个技能
              </Text>
              <Tooltip title="刷新">
                <Button size="small" type="text" icon={<ReloadOutlined />} onClick={fetchSkills} loading={loading} />
              </Tooltip>
            </Flex>

            {/* Skill list */}
            <div style={{ flex: 1, overflow: 'auto' }}>
              {loading ? (
                <div style={{ textAlign: 'center', padding: '40px 0' }}>
                  <Spin />
                </div>
              ) : filteredSkills.length === 0 ? (
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description={search ? '未找到匹配的技能' : '暂无可用技能'}
                  style={{ margin: '24px 0' }}
                />
              ) : (
                filteredSkills.map((skill) => {
                  const isSelected = selectedSkill?.name === skill.name;
                  const isExpanded = expandedSkills.has(skill.name);
                  const fileTree = parseScriptsToTree(skill.scripts);
                  const hasFiles = fileTree.length > 0;

                  return (
                    <div key={skill.name} style={{ marginBottom: 4 }}>
                      {/* Skill header */}
                      <Flex
                        align="center"
                        gap={6}
                        onClick={() => handleSelectSkill(skill)}
                        style={{
                          padding: '6px 8px',
                          borderRadius: 6,
                          cursor: 'pointer',
                          background: isSelected ? 'var(--color-slate)' : 'transparent',
                          transition: 'background 0.15s',
                        }}
                        onMouseEnter={(e) => { if (!isSelected) (e.currentTarget as HTMLElement).style.background = '#f5f5f5'; }}
                        onMouseLeave={(e) => { if (!isSelected) (e.currentTarget as HTMLElement).style.background = 'transparent'; }}
                      >
                        <span style={{ fontSize: 16, flexShrink: 0 }}>
                          <ToolOutlined style={{ color: isSelected ? 'var(--color-amber)' : '#9ca3af' }} />
                        </span>
                        <Flex vertical style={{ flex: 1, minWidth: 0 }}>
                          <Flex align="center" gap={4}>
                            <Text strong style={{ fontSize: 13, lineHeight: '20px' }}>{skill.name}</Text>
                            {skill.source === 'builtin' && (
                              <Tag color="default" style={{ fontSize: 10, lineHeight: '16px', padding: '0 4px', margin: 0, border: 'none' }}>内置</Tag>
                            )}
                            {skill.enabled
                              ? <CheckCircleOutlined style={{ color: '#52c41a', fontSize: 12 }} />
                              : <StopOutlined style={{ color: '#d9d9d9', fontSize: 12 }} />
                            }
                          </Flex>
                          {skill.description && (
                            <Text type="secondary" ellipsis style={{ fontSize: 11, lineHeight: '16px' }}>
                              {skill.description}
                            </Text>
                          )}
                        </Flex>
                        {hasFiles && (
                          <Text type="secondary" style={{ fontSize: 11, flexShrink: 0 }}>
                            {fileTree.length} 项
                          </Text>
                        )}
                      </Flex>

                      {/* File tree - expand when selected */}
                      {isSelected && hasFiles && (
                        <div style={{ paddingLeft: 8, marginTop: 2 }}>
                          <Tree
                            showIcon
                            treeData={treeData}
                            defaultExpandedKeys={expandedKeys}
                            selectedKeys={selectedFilePath ? [selectedFilePath] : []}
                            onSelect={([key], info) => {
                              if (key) handleFileSelect(key as string, info);
                            }}
                            style={{ fontSize: 12, background: 'transparent' }}
                            switcherIcon={(props: any) =>
                              props.expanded
                                ? <FolderOpenOutlined style={{ color: '#f0b429', fontSize: 12 }} />
                                : <FolderOutlined style={{ color: '#f0b429', fontSize: 12 }} />
                            }
                          />
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </Flex>
        </Card>

        {/* ===== RIGHT: editor ===== */}
        <Card
          size="small"
          style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}
          styles={{ body: { flex: 1, overflow: 'hidden', padding: 0, display: 'flex', flexDirection: 'column' } }}
        >
          {!selectedSkill ? (
            <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Empty
                image={<ToolOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
                description={
                  <div style={{ marginTop: 8 }}>
                    <Text type="secondary" style={{ fontSize: 14 }}>选择一个技能开始编辑</Text>
                    <div style={{ marginTop: 4 }}>
                      <Text type="secondary" style={{ fontSize: 12 }}>左侧列表展示技能及其文件结构</Text>
                    </div>
                  </div>
                }
              />
            </div>
          ) : (
            <Flex vertical style={{ height: '100%' }}>
              {/* Editor header */}
              <Flex
                align="center"
                justify="space-between"
                style={{
                  padding: '12px 16px',
                  borderBottom: '1px solid var(--color-border)',
                  flexShrink: 0,
                }}
              >
                <Flex align="center" gap={8}>
                  <div>
                    <Flex align="center" gap={6}>
                      <Title level={5} style={{ margin: 0 }}>{selectedSkill.name}</Title>
                      {selectedSkill.emoji && <span style={{ fontSize: 18 }}>{selectedSkill.emoji}</span>}
                    </Flex>
                    {selectedFilePath ? (
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        <FileOutlined style={{ marginRight: 4 }} />
                        {selectedFilePath}
                        <Tag style={{ marginLeft: 6, fontSize: 10 }} color="default">{getFileLabelByPath(selectedFilePath)}</Tag>
                      </Text>
                    ) : (
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        <CodeOutlined style={{ marginRight: 4 }} />
                        SKILL.md
                        <Tag style={{ marginLeft: 6, fontSize: 10 }} color="blue">主内容</Tag>
                      </Text>
                    )}
                  </div>
                </Flex>

                <Flex gap={8} align="center">
                  {!isMainFile && currentContent ? (
                    <Text type="secondary" style={{ fontSize: 11 }}>保存仅对 SKILL.md 生效</Text>
                  ) : null}
                  <Button size="small" onClick={handleReset}>重置</Button>
                  <Button
                    type="primary"
                    size="small"
                    icon={<SaveOutlined />}
                    loading={saving}
                    onClick={handleSave}
                  >
                    保存
                  </Button>
                </Flex>
              </Flex>

              {/* Editor body */}
              <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
                <Tabs
                  activeKey={activeTab}
                  onChange={(k) => setActiveTab(k as 'edit' | 'preview')}
                  size="small"
                  style={{ margin: '0 16px', flexShrink: 0 }}
                  items={[
                    {
                      key: 'edit',
                      label: (
                        <span><EditOutlined style={{ marginRight: 4 }} />编辑</span>
                      ),
                    },
                    {
                      key: 'preview',
                      label: (
                        <span><ReadOutlined style={{ marginRight: 4 }} />预览</span>
                      ),
                    },
                  ]}
                />

                <div style={{ flex: 1, overflow: 'auto', padding: '0 16px 16px' }}>
                  {activeTab === 'edit' ? (
                    <TextArea
                      value={currentContent}
                      onChange={(e) => {
                        setEditedFiles((prev) => ({ ...prev, [currentFileKey]: e.target.value }));
                      }}
                      style={{
                        width: '100%',
                        height: '100%',
                        minHeight: 300,
                        fontFamily: "'JetBrains Mono', 'Fira Code', 'SF Mono', Consolas, monospace",
                        fontSize: 13,
                        lineHeight: 1.6,
                        borderRadius: 8,
                        border: '1px solid var(--color-border)',
                        padding: 12,
                        resize: 'none',
                      }}
                      spellCheck={false}
                    />
                  ) : (
                    <div
                      className="report-markdown"
                      style={{
                        padding: '16px 20px',
                        background: '#fafafa',
                        borderRadius: 8,
                        border: '1px solid var(--color-border)',
                        minHeight: 300,
                      }}
                    >
                      {!isMainFile && !editedFiles[currentFileKey] ? (
                        <Alert
                          type="info"
                          message="文件预览"
                          description={`「${currentFileKey}」的文件内容暂不支持单独获取。您可以在编辑器中查看和编辑此技能的主内容（SKILL.md）。`}
                          showIcon
                          style={{ marginBottom: 16 }}
                        />
                      ) : null}
                      <pre style={{ whiteSpace: 'pre-wrap', fontFamily: "'JetBrains Mono', monospace", fontSize: 13, lineHeight: 1.7, margin: 0 }}>
                        {currentContent}
                      </pre>
                    </div>
                  )}
                </div>
              </div>

              {/* Status bar */}
              <Flex
                align="center"
                justify="space-between"
                style={{
                  padding: '6px 16px',
                  borderTop: '1px solid var(--color-border)',
                  background: '#fafafa',
                  flexShrink: 0,
                }}
              >
                <Text type="secondary" style={{ fontSize: 11 }}>
                  {selectedSkill.source === 'builtin' ? '🛠️ 内置技能' : '📦 自定义技能'}
                  {' · '}
                  最后更新: {new Date(selectedSkill.last_updated).toLocaleString('zh-CN')}
                </Text>
                <Text type="secondary" style={{ fontSize: 11 }}>
                  {currentContent.length} 字符 · {currentFileKey}
                </Text>
              </Flex>
            </Flex>
          )}
        </Card>
      </Flex>
    </div>
  );
}
