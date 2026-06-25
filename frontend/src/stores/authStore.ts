import { create } from 'zustand';
import apiClient from '../api/client';

const ROLE_HIERARCHY: Record<string, number> = {
  hr: 0,
  team_leader: 1,
  superadmin: 2,
};

interface UserInfo {
  id: number;
  username: string;
  display_name: string;
  role: string;
  department: string;
  leader_id: number | null;
  is_active: boolean;
}

interface AuthState {
  token: string | null;
  isAuthenticated: boolean;
  user: UserInfo | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  checkAuth: () => boolean;
  fetchUserInfo: () => Promise<void>;
  /** 当前用户是否有指定角色之一 */
  hasRole: (roles: string[]) => boolean;
  /** 当前用户角色是否 >= 指定层级 */
  isAtLeast: (minRole: string) => boolean;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: localStorage.getItem('access_token'),
  isAuthenticated: !!localStorage.getItem('access_token'),
  user: null,

  login: async (username: string, password: string) => {
    const { data } = await apiClient.post('/auth/login', { username, password });
    localStorage.setItem('access_token', data.access_token);
    set({ token: data.access_token, isAuthenticated: true });
    // 登录后立即获取用户信息
    try {
      const meResp = await apiClient.get('/auth/me');
      set({ user: meResp.data });
    } catch {
      // 如果获取失败，不阻塞登录流程
    }
  },

  logout: () => {
    localStorage.removeItem('access_token');
    set({ token: null, isAuthenticated: false, user: null });
  },

  checkAuth: () => {
    const token = localStorage.getItem('access_token');
    if (token) {
      set({ token, isAuthenticated: true });
      return true;
    }
    set({ token: null, isAuthenticated: false, user: null });
    return false;
  },

  fetchUserInfo: async () => {
    try {
      const { data } = await apiClient.get('/auth/me');
      set({ user: data });
    } catch {
      // ignore
    }
  },

  hasRole: (roles: string[]) => {
    const user = get().user;
    if (!user) return false;
    return roles.includes(user.role);
  },

  isAtLeast: (minRole: string) => {
    const user = get().user;
    if (!user) return false;
    const minLevel = ROLE_HIERARCHY[minRole] ?? 0;
    const userLevel = ROLE_HIERARCHY[user.role] ?? -1;
    return userLevel >= minLevel;
  },
}));
