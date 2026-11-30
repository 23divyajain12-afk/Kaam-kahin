
import React from 'react';
import { BrowserRouter, Navigate, Outlet, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './app/AuthContext';
import { isEmployerProfileComplete, isWorkerProfileComplete } from './app/profileCompletion';
import { apiFetch } from './lib/api';
import { t } from './lib/i18n';
import BottomNav from './components/BottomNav';
import LandingPage from './features/auth/LandingPage';
import SignupPage from './features/auth/SignupPage';
import LoginPage from './features/auth/LoginPage';
import ChooseRolePage from './features/auth/ChooseRolePage';
import WorkerProfilePage from './features/profile/WorkerProfilePage';
import EmployerProfilePage from './features/profile/EmployerProfilePage';
import MySkillsPage from './features/profile/MySkillsPage';
import LocationPage from './features/profile/LocationPage';
import WorkerHomePage from './features/jobs/WorkerHomePage';
import EmployerHomePage from './features/jobs/EmployerHomePage';
import NotificationsPage from './features/jobs/NotificationsPage';
import MyWorkPage from './features/jobs/MyWorkPage';
import AssignmentDetailPage from './features/jobs/AssignmentDetailPage';

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) {
    return <LoadingPage />;
  }

  if (!user) return <Navigate to="/login" replace />;

  return children;
}

function LoadingPage() {
  return (
    <div
      className="kk-dark-backdrop min-h-screen flex flex-col items-center justify-center font-mukta gap-3"
      style={{ color: '#AEB8FF' }}
    >
      <div
        className="w-14 h-14 rounded-2xl flex items-center justify-center text-2xl animate-pulse"
        style={{
          background: 'linear-gradient(135deg, #FFBD50, #FF8B32)',
          color: '#1A1333'
        }}
        aria-hidden="true"
      >
        🎙️
      </div>
      <span className="text-base font-bold">Kaam Kahin…</span>
    </div>
  );
}

function HomeRoute() {
  const { user, loading } = useAuth();

  if (loading) return <LoadingPage />;
  if (!user) return <LandingPage />;
  if (user.is_employer) return <Navigate to="/employer/home" replace />;
  if (user.is_worker) return <Navigate to="/worker/home" replace />;

  return <Navigate to="/choose-role" replace />;
}

function RoleHomeRoute({ role }) {
  const { user, lang } = useAuth();
  const [result, setResult] = React.useState({
    role: null,
    status: 'loading',
    error: ''
  });

  const roleEnabled = role === 'worker'
    ? user?.is_worker
    : user?.is_employer;

  React.useEffect(() => {
    if (!roleEnabled) return undefined;

    let active = true;

    setResult({ role, status: 'loading', error: '' });

    const endpoint = role === 'worker'
      ? '/api/workers/profile'
      : '/api/employers/profile';

    apiFetch(endpoint)
      .then((profile) => {
        if (!active) return;

        const complete = role === 'worker'
          ? isWorkerProfileComplete(profile)
          : isEmployerProfileComplete(profile);

        setResult({
          role,
          status: complete ? 'ready' : 'incomplete',
          error: ''
        });
      })
      .catch((error) => {
        if (active) {
          setResult({
            role,
            status: 'error',
            error: error.message
          });
        }
      });

    return () => {
      active = false;
    };
  }, [role, roleEnabled]);

  if (!roleEnabled) {
    const home = user?.is_employer
      ? '/employer/home'
      : user?.is_worker
        ? '/worker/home'
        : '/choose-role';

    return <Navigate to={home} replace />;
  }

  if (result.role !== role || result.status === 'loading') {
    return <LoadingPage />;
  }

  if (result.status === 'incomplete') {
    return (
      <Navigate
        to={role === 'worker' ? '/worker/profile' : '/employer/profile'}
        replace
      />
    );
  }

  if (result.status === 'error') {
    return (
      <main className="kk-light-backdrop min-h-screen font-mukta">
        <div className="kk-shell p-5 justify-center">
          <div className="kk-card p-6 space-y-3 text-center">
            <div className="text-3xl" aria-hidden="true">⚠️</div>
            <p role="alert" className="worker-error text-sm">
              {result.error}
            </p>
            <p
              className="text-base font-medium"
              style={{ color: 'var(--dhuan)' }}
            >
              {t('profileCheckFailed', lang)}
            </p>
          </div>
        </div>
      </main>
    );
  }

  return role === 'worker'
    ? <WorkerHomePage />
    : <EmployerHomePage />;
}

function AuthenticatedLayout() {
  const { user, lang } = useAuth();

  return (
    <>
      <Outlet />
      {user && (
        <BottomNav
          role={user.is_employer ? 'employer' : 'worker'}
          lang={lang}
        />
      )}
    </>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomeRoute />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/login" element={<LoginPage />} />

          <Route element={<AuthenticatedLayout />}>
            <Route path="/choose-role" element={<ChooseRolePage />} />

            <Route
              path="/worker/profile"
              element={
                <ProtectedRoute>
                  <WorkerProfilePage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/worker/skills"
              element={
                <ProtectedRoute>
                  <MySkillsPage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/employer/profile"
              element={
                <ProtectedRoute>
                  <EmployerProfilePage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/location"
              element={
                <ProtectedRoute>
                  <LocationPage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/worker/home"
              element={
                <ProtectedRoute>
                  <RoleHomeRoute role="worker" />
                </ProtectedRoute>
              }
            />

            <Route
              path="/employer/home"
              element={
                <ProtectedRoute>
                  <RoleHomeRoute role="employer" />
                </ProtectedRoute>
              }
            />

            <Route
              path="/notifications"
              element={
                <ProtectedRoute>
                  <NotificationsPage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/my-work"
              element={
                <ProtectedRoute>
                  <MyWorkPage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/assignments/:assignmentId"
              element={
                <ProtectedRoute>
                  <AssignmentDetailPage />
                </ProtectedRoute>
              }
            />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
