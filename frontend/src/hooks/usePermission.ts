import { useAuthStore } from '../stores/authStore';

const ROLE_HIERARCHY: Record<string, number> = {
  hr: 0,
  team_leader: 1,
  superadmin: 2,
};

/**
 * 当前用户是否拥有指定角色之一。
 */
export function useRole(...roles: string[]): boolean {
  const user = useAuthStore((s) => s.user);
  if (!user) return false;
  return roles.includes(user.role);
}

/**
 * 当前用户角色是否 >= 指定层级。
 * 层级：hr(0) < team_leader(1) < superadmin(2)
 */
export function useRoleAtLeast(minRole: string): boolean {
  const user = useAuthStore((s) => s.user);
  if (!user) return false;
  const minLevel = ROLE_HIERARCHY[minRole] ?? 0;
  const userLevel = ROLE_HIERARCHY[user.role] ?? -1;
  return userLevel >= minLevel;
}

/**
 * 当前用户是否为超级管理员。
 */
export function useIsSuperadmin(): boolean {
  return useRole('superadmin');
}

/**
 * 当前用户是否为组长。
 */
export function useIsTeamLeader(): boolean {
  return useRole('team_leader');
}

/**
 * 当前用户是否为 HR。
 */
export function useIsHr(): boolean {
  return useRole('hr');
}
