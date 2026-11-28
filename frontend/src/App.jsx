import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './app/AuthContext';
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
    return (
      <div className="min-h-screen flex items-center justify-center font-mukta text-xl" style={{ background: 'var(--chuna)', color: 'var(--dhuan)' }}>
        …
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/login" element={<LoginPage />} />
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
            element={<ProtectedRoute><WorkerHomePage /></ProtectedRoute>}
          />
          <Route
            path="/employer/home"
            element={<ProtectedRoute><EmployerHomePage /></ProtectedRoute>}
          />
          <Route
            path="/notifications"
            element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>}
          />
          <Route
            path="/my-work"
            element={<ProtectedRoute><MyWorkPage /></ProtectedRoute>}
          />
          <Route
            path="/assignments/:assignmentId"
            element={<ProtectedRoute><AssignmentDetailPage /></ProtectedRoute>}
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
