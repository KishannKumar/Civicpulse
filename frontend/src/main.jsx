import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';

import './styles/tokens.css';
import './styles/global.css';

import { I18nProvider, useI18n } from './i18n';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';

import LandingPage from './pages/public/LandingPage';
import AuthPage from './pages/public/AuthPage';

import ResidentLayout from './pages/resident/ResidentLayout';
import ResidentDashboard from './pages/resident/ResidentDashboard';
import ReportIssuePage from './pages/resident/ReportIssuePage';
import MyComplaintsPage from './pages/resident/MyComplaintsPage';
import ResidentComplaintDetailPage from './pages/resident/ResidentComplaintDetailPage';
import ResidentProfilePage from './pages/resident/ResidentProfilePage';
import ResidentHelpPage from './pages/resident/ResidentHelpPage';

import OfficerLayout from './pages/officer/OfficerLayout';
import OfficerOverviewPage from './pages/officer/OfficerOverviewPage';
import ComplaintManagementPage from './pages/officer/ComplaintManagementPage';
import OfficerComplaintDetailPage from './pages/officer/OfficerComplaintDetailPage';
import PriorityQueuePage from './pages/officer/PriorityQueuePage';
import AiIntelligenceHubPage from './pages/officer/AiIntelligenceHubPage';
import CivicRiskRadarPage from './pages/officer/CivicRiskRadarPage';
import AnalyticsReportsPage from './pages/officer/AnalyticsReportsPage';
import OfficerSettingsPage from './pages/officer/OfficerSettingsPage';

function RequireRole({ allowedRole, children }) {
  const { user, checkingSession } = useAuth();
  const { t } = useI18n();

  if (checkingSession) {
    return (
      <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', background: 'var(--bg-main)' }}>
        <div className="cp-card" style={{ padding: 28 }}>
          <h2 style={{ fontSize: 18 }}>{t('brand.name')}</h2>
          <p style={{ color: 'var(--text-secondary)', marginTop: 6 }}>{t('common.loading')}</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (user.role !== allowedRole) {
    return (
      <Navigate
        to={user.role === 'officer' ? '/officer/overview' : '/resident/dashboard'}
        replace
      />
    );
  }

  return children;
}

function AppRoutes() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<AuthPage defaultMode="login" />} />
      <Route path="/register" element={<AuthPage defaultMode="register" />} />

      {/* Resident Portal */}
      <Route
        path="/resident"
        element={
          <RequireRole allowedRole="resident">
            <ResidentLayout />
          </RequireRole>
        }
      >
        <Route index element={<Navigate to="/resident/dashboard" replace />} />
        <Route path="dashboard" element={<ResidentDashboard />} />
        <Route path="report" element={<ReportIssuePage />} />
        <Route path="complaints" element={<MyComplaintsPage />} />
        <Route path="complaints/:complaintId" element={<ResidentComplaintDetailPage />} />
        <Route path="profile" element={<ResidentProfilePage />} />
        <Route path="help" element={<ResidentHelpPage />} />
      </Route>

      {/* Officer Portal */}
      <Route
        path="/officer"
        element={
          <RequireRole allowedRole="officer">
            <OfficerLayout />
          </RequireRole>
        }
      >
        <Route index element={<Navigate to="/officer/overview" replace />} />
        <Route path="overview" element={<OfficerOverviewPage />} />
        <Route path="complaints" element={<ComplaintManagementPage />} />
        <Route path="complaints/:complaintId" element={<OfficerComplaintDetailPage />} />
        <Route path="priority-queue" element={<PriorityQueuePage />} />
        <Route path="intelligence" element={<AiIntelligenceHubPage />} />
        <Route path="radar" element={<CivicRiskRadarPage />} />
        <Route path="analytics" element={<AnalyticsReportsPage />} />
        <Route path="settings" element={<OfficerSettingsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <I18nProvider>
      <AuthProvider>
        <ToastProvider>
          <BrowserRouter>
            <AppRoutes />
          </BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </I18nProvider>
  </React.StrictMode>
);
