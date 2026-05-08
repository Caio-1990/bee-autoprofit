import { useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { MandatoryTotpSetupPage } from "./pages/MandatoryTotpSetupPage";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { Require2faComplete } from "./components/Require2faComplete";
import { AppLayout } from "./layout/AppLayout";
import { SettingsLayout } from "./layout/SettingsLayout";
import { DashboardPage } from "./pages/DashboardPage";
import { FinancePage } from "./pages/FinancePage";
import { SimulatorPage } from "./pages/SimulatorPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { LoginPage } from "./pages/LoginPage";
import { ResetPasswordPage } from "./pages/ResetPasswordPage";
import { AcceptEmployeeInvitePage } from "./pages/AcceptEmployeeInvitePage";
import { RegisterPage } from "./pages/RegisterPage";
import { SuperadminInvitesPage } from "./pages/SuperadminInvitesPage";
import { SalesSettingsPage } from "./pages/SalesSettingsPage";
import { SettingsIndexPage } from "./pages/SettingsIndexPage";
import { TeamInvitePage } from "./pages/TeamInvitePage";
import { SecuritySettingsPage } from "./pages/SecuritySettingsPage";
import { TeamUsersPage } from "./pages/TeamUsersPage";
import { VehicleDetailPage } from "./pages/VehicleDetailPage";
import { VehiclesPage } from "./pages/VehiclesPage";
import { BankAccountsPage } from "./pages/BankAccountsPage";
import { IntegrationsPage } from "./pages/IntegrationsPage";
import { EmployeeDetailPage } from "./pages/EmployeeDetailPage";
import { CommissionsPage } from "./pages/CommissionsPage";
import { EmployeesPage } from "./pages/EmployeesPage";
import { SalesPerformancePage } from "./pages/SalesPerformancePage";

export default function App() {
  useEffect(() => {
    document.getElementById("app-splash")?.remove();
  }, []);

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/recuperar-senha" element={<ForgotPasswordPage />} />
      <Route path="/redefinir-senha" element={<ResetPasswordPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/superadmin/invites" element={<SuperadminInvitesPage />} />
      <Route path="/invite/employee" element={<AcceptEmployeeInvitePage />} />
      <Route element={<ProtectedRoute />}>
        <Route path="account/seguranca/setup-obrigatorio" element={<MandatoryTotpSetupPage />} />
        <Route element={<Require2faComplete />}>
          <Route element={<AppLayout />}>
            <Route index element={<DashboardPage />} />
            <Route path="vehicles" element={<VehiclesPage />} />
            <Route path="vehicles/:vehicleId" element={<VehicleDetailPage />} />
            <Route path="employees" element={<EmployeesPage />} />
            <Route path="employees/:id" element={<EmployeeDetailPage />} />
            <Route path="commissions" element={<CommissionsPage />} />
            <Route path="performance" element={<SalesPerformancePage />} />
            <Route path="finance" element={<FinancePage />} />
            <Route path="simulator" element={<SimulatorPage />} />
            <Route path="account/seguranca" element={<SecuritySettingsPage />} />
            <Route path="settings" element={<SettingsLayout />}>
              <Route index element={<SettingsIndexPage />} />
              <Route path="team" element={<TeamUsersPage />} />
              <Route path="invite" element={<TeamInvitePage />} />
              <Route path="sales" element={<SalesSettingsPage />} />
              <Route path="bank-accounts" element={<BankAccountsPage />} />
              <Route path="integrations" element={<IntegrationsPage />} />
            </Route>
            <Route path="team/users" element={<Navigate to="/settings/team" replace />} />
            <Route path="team/invite" element={<Navigate to="/settings/invite" replace />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
