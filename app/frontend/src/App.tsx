import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import AuthLayout from './components/AuthLayout';

// Page components
import LoginPage from './pages/Login';
import ChangePasswordPage from './pages/ChangePassword';
import DashboardPage from './pages/Dashboard';
import SchemesListPage from './pages/Schemes/List';
import SchemeCreatePage from './pages/Schemes/Create';
import MappingsPage from './pages/Schemes/Mappings';
import StepsPage from './pages/Schemes/Steps';
import LogsPage from './pages/Logs';
import AlertsPage from './pages/Alerts';
import WritebackRulesListPage from './pages/WritebackRules/List';

// Auth guard component for protected routes
function RequireAuth({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem('admin_token');
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

function App() {
  return (
    <ConfigProvider>
      <BrowserRouter basename="/admin">
        <Routes>
          {/* Public route */}
          <Route path="/login" element={<LoginPage />} />

          {/* Protected routes wrapped in AuthLayout */}
          <Route
            path="/"
            element={
              <RequireAuth>
                <AuthLayout />
              </RequireAuth>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="change-password" element={<ChangePasswordPage />} />
            <Route path="schemes" element={<SchemesListPage />} />
            <Route path="schemes/create" element={<SchemeCreatePage />} />
            <Route path="schemes/:id/edit" element={<SchemeCreatePage />} />
            <Route path="schemes/:id/mappings" element={<MappingsPage />} />
            <Route path="schemes/:id/steps" element={<StepsPage />} />
            <Route path="writeback-rules" element={<WritebackRulesListPage />} />
            <Route path="logs" element={<LogsPage />} />
            <Route path="settings/alerts" element={<AlertsPage />} />
          </Route>

          {/* Catch-all redirect */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  );
}

export default App;
