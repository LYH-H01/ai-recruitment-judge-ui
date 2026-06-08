import { Routes, Route, Navigate } from 'react-router-dom';
import AppLayout from './layout';
import LoginPage from '../pages/Login';
import CandidateList from '../pages/CandidateList';
import CandidateDetail from '../pages/CandidateDetail';
import Workspace from '../pages/Workspace';
import SkillManagement from '../pages/SkillManagement';
import Settings from '../pages/Settings';
import { useAuthStore } from '../stores/authStore';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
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
        <Route path="candidates" element={<CandidateList />} />
        <Route path="candidates/:id" element={<CandidateDetail />} />
        <Route path="skills" element={<SkillManagement />} />
        <Route path="settings" element={<Settings />} />
      </Route>
    </Routes>
  );
}
