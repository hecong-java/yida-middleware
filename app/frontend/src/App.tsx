import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import AuthLayout from './components/AuthLayout';

// Task 1 page components
import LoginPage from './pages/Login';
import ChangePasswordPage from './pages/ChangePassword';
import DashboardPage from './pages/Dashboard';
import SchemesListPage from './pages/Schemes/List';

// Placeholder page components -- replaced by Plan 07 Task 2
function SchemeCreatePlaceholder() {
  return <div>Scheme Create placeholder</div>;
}

function SchemeEditPlaceholder() {
  return <div>Scheme Edit placeholder</div>;
}

function MappingsPlaceholder() {
  return <div>Mappings placeholder</div>;
}

function LogsPlaceholder() {
  return <div>Logs placeholder</div>;
}

function AlertsPlaceholder() {
  return <div>Alerts placeholder</div>;
}

// Auth guard component for protected routes
function RequireAuth({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem('admin_token');
  if (!token) {
    return <Navigate to="/admin/login" replace />;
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
            <Route path="schemes/create" element={<SchemeCreatePlaceholder />} />
            <Route path="schemes/:id/edit" element={<SchemeEditPlaceholder />} />
            <Route path="schemes/:id/mappings" element={<MappingsPlaceholder />} />
            <Route path="logs" element={<LogsPlaceholder />} />
            <Route path="settings/alerts" element={<AlertsPlaceholder />} />
          </Route>

          {/* Catch-all redirect */}
          <Route path="*" element={<Navigate to="/admin/" replace />} />
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  );
}

export default App;
