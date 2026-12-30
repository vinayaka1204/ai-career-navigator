import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { Layout } from './components/Layout';
import { ProtectedRoute } from './components/ProtectedRoute';

import { LandingPage } from './pages/LandingPage';
import { SignupPage } from './pages/SignupPage';
import { LoginPage } from './pages/LoginPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';
import { DashboardPage } from './pages/DashboardPage';
import { ProfilePage } from './pages/ProfilePage';
import { ResumeUploadPage } from './pages/ResumeUploadPage';
import { ResumeAnalysisPage } from './pages/ResumeAnalysisPage';
import { ResumeImprovePage } from './pages/ResumeImprovePage';
import { JobSearchPage } from './pages/JobSearchPage';
import { JobDetailsPage } from './pages/JobDetailsPage';
import { RecommendationsPage } from './pages/RecommendationsPage';
import { SavedJobsPage } from './pages/SavedJobsPage';
import { JobApplicationPage } from './pages/JobApplicationPage';
import { ApplicationTrackerPage } from './pages/ApplicationTrackerPage';
import { CareerRoadmapPage } from './pages/CareerRoadmapPage';
import { SkillGapPage } from './pages/SkillGapPage';
import { ChatbotPage } from './pages/ChatbotPage';
import { InterviewPrepPage } from './pages/InterviewPrepPage';
import { MockInterviewPage } from './pages/MockInterviewPage';
import { CoverLetterPage } from './pages/CoverLetterPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { SettingsPage } from './pages/SettingsPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';

const withLayout = (node: React.ReactNode, adminOnly = false) => (
  <ProtectedRoute adminOnly={adminOnly}>
    <Layout>{node}</Layout>
  </ProtectedRoute>
);

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/signup" element={<SignupPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />

            {/* Authenticated Workspace (25 pages total) */}
            <Route path="/dashboard" element={withLayout(<DashboardPage />)} />
            <Route path="/profile" element={withLayout(<ProfilePage />)} />
            <Route path="/resumes/upload" element={withLayout(<ResumeUploadPage />)} />
            <Route path="/resumes/analysis" element={withLayout(<ResumeAnalysisPage />)} />
            <Route path="/resumes/improve" element={withLayout(<ResumeImprovePage />)} />
            <Route path="/jobs" element={withLayout(<JobSearchPage />)} />
            <Route path="/jobs/:id" element={withLayout(<JobDetailsPage />)} />
            <Route path="/recommendations" element={withLayout(<RecommendationsPage />)} />
            <Route path="/saved-jobs" element={withLayout(<SavedJobsPage />)} />
            <Route path="/apply/:jobId" element={withLayout(<JobApplicationPage />)} />
            <Route path="/applications" element={withLayout(<ApplicationTrackerPage />)} />
            <Route path="/career/roadmap" element={withLayout(<CareerRoadmapPage />)} />
            <Route path="/career/skill-gap" element={withLayout(<SkillGapPage />)} />
            <Route path="/chatbot" element={withLayout(<ChatbotPage />)} />
            <Route path="/interviews" element={withLayout(<InterviewPrepPage />)} />
            <Route path="/mock-interview" element={withLayout(<MockInterviewPage />)} />
            <Route path="/cover-letters" element={withLayout(<CoverLetterPage />)} />
            <Route path="/analytics" element={withLayout(<AnalyticsPage />)} />
            <Route path="/notifications" element={withLayout(<NotificationsPage />)} />
            <Route path="/settings" element={withLayout(<SettingsPage />)} />
            <Route path="/admin" element={withLayout(<AdminDashboardPage />, true)} />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
