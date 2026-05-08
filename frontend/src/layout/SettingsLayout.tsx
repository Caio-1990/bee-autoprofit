import { NavLink, Outlet } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { useAuthMe } from "../hooks/useAuthMe";

export function SettingsLayout() {
  const { me } = useAuthMe();
  const canTeam = me?.capabilities?.includes("users.read") === true || me?.capabilities?.includes("users.manage") === true;
  const canInvite = me?.capabilities?.includes("users.manage") === true;
  const canSales = me?.capabilities?.includes("settings.read") === true || me?.capabilities?.includes("settings.write") === true;
  const canBankAccounts = me?.capabilities?.includes("finance.read") === true;
  const canIntegrations =
    me?.capabilities?.includes("integrations.manage") === true && me?.tenant_crm_integration_enabled === true;
  const showSettingsNav = canTeam || canInvite || canSales || canBankAccounts || canIntegrations;

  return (
    <div className="settings-layout">
      <header style={{ marginBottom: "1.25rem" }}>
        <h1 style={{ margin: "0 0 0.35rem" }}>Configurações</h1>
        <p className="muted dashboard-intro" style={{ margin: 0 }}>
          <span>Equipa, convites e definições de vendas.</span>
          <HelpTip label="O que encontra aqui">
            <span>
              Utilizadores e convites para novas contas, mais metas e comissões usadas no painel de vendas. O menu
              mostra apenas as áreas a que tem acesso.
            </span>
          </HelpTip>
        </p>
      </header>

      <nav className="settings-subnav" aria-label="Secções de configuração">
        {showSettingsNav ? (
          <NavLink
            to="/settings"
            end
            className={({ isActive }) => `settings-subnav__link${isActive ? " is-active" : ""}`}
          >
            Visão geral
          </NavLink>
        ) : null}
        {canTeam ? (
          <NavLink
            to="/settings/team"
            className={({ isActive }) => `settings-subnav__link${isActive ? " is-active" : ""}`}
          >
            Equipa
          </NavLink>
        ) : null}
        {canInvite ? (
          <NavLink
            to="/settings/invite"
            className={({ isActive }) => `settings-subnav__link${isActive ? " is-active" : ""}`}
          >
            Convidar equipa
          </NavLink>
        ) : null}
        {canSales ? (
          <NavLink
            to="/settings/sales"
            className={({ isActive }) => `settings-subnav__link${isActive ? " is-active" : ""}`}
          >
            Metas e comissões
          </NavLink>
        ) : null}
        {canBankAccounts ? (
          <NavLink
            to="/settings/bank-accounts"
            className={({ isActive }) => `settings-subnav__link${isActive ? " is-active" : ""}`}
          >
            Contas bancárias
          </NavLink>
        ) : null}
        {canIntegrations ? (
          <NavLink
            to="/settings/integrations"
            className={({ isActive }) => `settings-subnav__link${isActive ? " is-active" : ""}`}
          >
            Integrações
          </NavLink>
        ) : null}
      </nav>

      <Outlet />
    </div>
  );
}
