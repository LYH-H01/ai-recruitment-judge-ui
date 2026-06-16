import apiClient from './client';

export interface SkillFile {
  name: string;
  path: string;
  type: 'file' | 'folder';
  children?: SkillFile[];
}

export interface Skill {
  name: string;
  description: string;
  version_text?: string;
  content: string;
  source: string;
  scripts: Record<string, any>;
  emoji: string;
  enabled: boolean;
  channels: string[];
  tags: string[];
  config: Record<string, any>;
  last_updated: string;
  /** Map of file path → file content for individual files in the skill tree.
   *  Only populated for mock/test skills; real API skills only have `content` (SKILL.md). */
  fileContents?: Record<string, string>;
}

export type SkillPositionType = 'sales' | 'delivery' | 'development';

export interface SkillListResponse {
  position_type: SkillPositionType;
  agent_id: string;
  skills: Skill[];
}

export interface SkillSaveResponse {
  created?: boolean;
  updated?: boolean;
  name: string;
  position_type?: string;
  agent_id?: string;
}

/**
 * Parse the scripts object into a flat list of file tree entries.
 * The scripts object has this structure:
 *   { "file.py": null, "folder": { "nested.py": null } }
 * null value = file, object value = folder
 */
export function parseScriptsToTree(
  scripts: Record<string, any>,
  basePath: string = '',
): SkillFile[] {
  const entries: SkillFile[] = [];
  if (!scripts) return entries;

  for (const [key, value] of Object.entries(scripts)) {
    const currentPath = basePath ? `${basePath}/${key}` : key;
    if (value === null) {
      // It's a file
      entries.push({ name: key, path: currentPath, type: 'file' });
    } else if (typeof value === 'object' && value !== null) {
      // It's a folder
      const children = parseScriptsToTree(value, currentPath);
      entries.push({ name: key, path: currentPath, type: 'folder', children });
    }
  }

  // Sort: folders first, then files, alphabetically
  entries.sort((a, b) => {
    if (a.type !== b.type) return a.type === 'folder' ? -1 : 1;
    return a.name.localeCompare(b.name);
  });

  return entries;
}

export async function getSkills(positionType: SkillPositionType): Promise<SkillListResponse> {
  const { data } = await apiClient.get('/skills', {
    params: { position_type: positionType },
  });
  if (Array.isArray(data)) {
    return { position_type: positionType, agent_id: '', skills: data };
  }
  return data;
}

export async function saveSkill(
  positionType: SkillPositionType,
  name: string,
  content: string,
): Promise<SkillSaveResponse> {
  const { data } = await apiClient.put('/skills/save', {
    position_type: positionType,
    name,
    source_name: name,
    content,
  });
  return data;
}
