import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { isLoggedIn } from './lib/auth';
import AuthPage from './pages/AuthPage';
import DashboardPage from './pages/DashboardPage';
import LinkDetailPage from './pages/LinkDetailPage';
import PreviewPage from './pages/PreviewPage';
import AdminDenunciasPage from './pages/AdminDenunciasPage';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  return isLoggedIn() ? <>{children}</> : <Navigate to="/" replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AuthPage />} />
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/links/:slug"
          element={
            <ProtectedRoute>
              <LinkDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/denuncias"
          element={
            <ProtectedRoute>
              <AdminDenunciasPage />
            </ProtectedRoute>
          }
        />
        {/* Rota pública — visitante clicando no link encurtado */}
        <Route path="/preview/:slug" element={<PreviewPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
