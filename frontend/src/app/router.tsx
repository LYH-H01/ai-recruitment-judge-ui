import { useEffect } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import AppLayout from './layout';
import LoginPage from '../pages/Login';
import CandidateList from '../pages/CandidateList';
import CandidateDetail from '../pages/CandidateDetail';
import InterviewWorkbench from '../pages/InterviewWorkbench';
import ResumeWorkbench from '../pages/ResumeWorkbench';
import Workspace from '../pages/Workspace';
import SkillManagement from '../pages/SkillManagement';
import Settings from '../pages/Settings';
import RoleGuard from '../components/RoleGuard';
import { useAuthStore } from '../stores/authStore';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const user = useAuthStore((s) => s.user);
  const fetchUserInfo = useAuthStore((s) => s.fetchUserInfo);

  useEffect(() => {
    // 如果已登录但没有用户信息，则获取
    if (isAuthenticated && !user) {
      fetchUserInfo();
    }
  }, [isAuthenticated, user, fetchUserInfo]);

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

export default function AppRouter() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/workspace" replace />} />
        <Route path="workspace" element={<Workspace />} />
        <Route path="workspace/resumes" element={<Navigate to="/workspace" replace />} />
        <Route path="workspace/interviews" element={<Navigate to="/workspace" replace />} />
        <Route path="workspace/:candidateId/resumes" element={<ResumeWorkbench />} />
        <Route path="workspace/:candidateId/interviews" element={<InterviewWorkbench />} />
        <Route path="candidates" element={<CandidateList />} />
        <Route path="candidates/:id" element={<CandidateDetail />} />
        <Route path="skills" element={<SkillManagement />} />
        <Route
          path="settings"
          element={
            <RoleGuard roles={['superadmin', 'team_leader']}>
              <Settings />
            </RoleGuard>
          }
        />
      </Route>
    </Routes>
  );
}
