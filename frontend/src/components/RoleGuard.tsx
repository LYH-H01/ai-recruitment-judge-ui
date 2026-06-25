import { Navigate } from 'react-router-dom';
import { useAuthStore } from '../stores/authStore';

interface RoleGuardProps {
  children: React.ReactNode;
  roles: string[];
  redirectTo?: string;
}

/**
 * 路由级角色守卫：只有拥有指定角色的用户才能访问子组件，
 * 否则重定向到 redirectTo（默认为 /workspace）。
 */
export default function RoleGuard({
  children,
  roles,
  redirectTo = '/workspace',
}: RoleGuardProps) {
  const user = useAuthStore((s) => s.user);
  if (!user || !roles.includes(user.role)) {
    return <Navigate to={redirectTo} replace />;
  }
  return <>{children}</>;
}
