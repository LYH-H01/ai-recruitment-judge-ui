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

export interface SkillSaveResponse {
  created: boolean;
  name: string;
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

export async function getSkills(): Promise<Skill[]> {
  const { data } = await apiClient.get('/skills');
  return data;
}

export async function saveSkill(name: string, content: string): Promise<SkillSaveResponse> {
  const { data } = await apiClient.post('/skills', { name, content });
  return data;
}
