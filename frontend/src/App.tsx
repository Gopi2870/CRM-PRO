import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { Layout } from './components/Layout';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { DashboardPage } from './pages/DashboardPage';
import { CustomersPage } from './pages/CustomersPage';
import { LeadsPage } from './pages/LeadsPage';
import { DealsPage } from './pages/DealsPage';
import { TasksPage } from './pages/TasksPage';
import { SupportPage } from './pages/SupportPage';
import { AIStudioPage } from './pages/AIStudioPage';
import { EmployeesPage } from './pages/EmployeesPage';
import { SettingsPage } from './pages/SettingsPage';
import { BusinessDiscoveryPage } from './pages/BusinessDiscoveryPage';
import { AICallingPage } from './pages/AICallingPage';
import { CampaignsPage } from './pages/CampaignsPage';
import { CallHistoryPage } from './pages/CallHistoryPage';
import { CallRecordingsPage } from './pages/CallRecordingsPage';
import { AIReportsPage } from './pages/AIReportsPage';

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return <>{children}</>;
};

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="discovery" element={<BusinessDiscoveryPage />} />
            <Route path="customers" element={<CustomersPage />} />
            <Route path="leads" element={<LeadsPage />} />
            <Route path="calling" element={<AICallingPage />} />
            <Route path="campaigns" element={<CampaignsPage />} />
            <Route path="call-history" element={<CallHistoryPage />} />
            <Route path="recordings" element={<CallRecordingsPage />} />
            <Route path="reports" element={<AIReportsPage />} />
            <Route path="deals" element={<DealsPage />} />
            <Route path="tasks" element={<TasksPage />} />
            <Route path="support" element={<SupportPage />} />
            <Route path="ai" element={<AIStudioPage />} />
            <Route path="employees" element={<EmployeesPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
