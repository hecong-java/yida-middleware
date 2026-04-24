import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import AuthLayout from './components/AuthLayout';

// Auth guard component for protected routes
function RequireAuth({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem('admin_token');
  if (!token) {
    return <Navigate to="/admin/login" replace />;
  }
  return <>{children}</>;
}

// Placeholder page components -- replaced by Plan 07 full implementations
function DashboardPlaceholder() {
  return <div>Dashboard placeholder</div>;
}

function SchemesListPlaceholder() {
  return <div>Schemes List placeholder</div>;
}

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

function ChangePasswordPlaceholder() {
  return <div>Change password placeholder</div>;
}

function LoginPagePlaceholder() {
  return <div>Login page placeholder</div>;
}

function App() {
  return (
    <ConfigProvider>
      <BrowserRouter basename="/admin">
        <Routes>
          {/* Public route */}
          <Route path="/login" element={<LoginPagePlaceholder />} />

          {/* Protected routes wrapped in AuthLayout */}
          <Route
            path="/"
            element={
              <RequireAuth>
                <AuthLayout />
              </RequireAuth>
            }
          >
            <Route index element={<DashboardPlaceholder />} />
            <Route path="change-password" element={<ChangePasswordPlaceholder />} />
            <Route path="schemes" element={<SchemesListPlaceholder />} />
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
