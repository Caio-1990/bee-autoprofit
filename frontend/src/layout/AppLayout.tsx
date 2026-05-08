import { useMemo, useState, type ReactNode } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { PwaInstallButton } from "../components/PwaInstallButton";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import { useTheme } from "../context/ThemeContext";

type NavItem = {
  to: string;
  label: string;
  icon: ReactNode;
  canSee: boolean;
};

function IconDashboard() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M3 13h8V3H3zm0 8h8v-6H3zm10 0h8V11h-8zm0-18v6h8V3z" />
    </svg>
  );
}

function IconCar() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M5 12.5 6.8 8h10.4l1.8 4.5M4 12h16a2 2 0 0 1 2 2v3h-2a2 2 0 1 1-4 0H8a2 2 0 1 1-4 0H2v-3a2 2 0 0 1 2-2Z" />
      <circle cx="7" cy="17" r="1.3" />
      <circle cx="17" cy="17" r="1.3" />
    </svg>
  );
}

function IconMoney() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M3 6h18v12H3z" />
      <circle cx="12" cy="12" r="3" />
      <path d="M7 9a2 2 0 0 1-2 2m12 2a2 2 0 0 1 2 2" />
    </svg>
  );
}

function IconCalc() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <rect x="6" y="3" width="12" height="18" rx="2" />
      <path d="M8.5 8h7M9 12h1m4 0h1m-6 3h1m4 0h1" />
    </svg>
  );
}

function IconSettings() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="m12 8 1.2-2.3 2.6.3.8 2.5 2.3 1.3-.9 2.4.9 2.4-2.3 1.3-.8 2.5-2.6.3L12 16l-1.2 2.3-2.6-.3-.8-2.5-2.3-1.3.9-2.4-.9-2.4 2.3-1.3.8-2.5 2.6-.3Z" />
      <circle cx="12" cy="12" r="2.6" />
    </svg>
  );
}

function IconMenu() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 6h16M4 12h16M4 18h16" />
    </svg>
  );
}

function IconSun() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r="4.5" />
      <path d="M12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M19.1 4.9l-1.6 1.6M6.5 17.5l-1.6 1.6" />
    </svg>
  );
}

function IconMoon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M20 14.2A8.3 8.3 0 1 1 9.8 4 6.7 6.7 0 0 0 20 14.2Z" />
    </svg>
  );
}

function IconLogout() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M15 16.5 19.5 12 15 7.5M19.2 12H9M12 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h6" />
    </svg>
  );
}

function IconShield() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3 5 6v6c0 4.5 3.2 8.7 7 10 3.8-1.3 7-5.5 7-10V6l-7-3Zm0 7v4M12 17h.01" />
    </svg>
  );
}

function IconPeople() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M16 11a3 3 0 1 0-3-3 3 3 0 0 0 3 3m-8 1a3 3 0 1 0-3-3 3 3 0 0 0 3 3m12 4v1H2v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6m2 0v1h-4v-1a4 4 0 0 0-2.5-3.7 5 5 0 0 0 2.5-4.3 5 5 0 0 0-5-5 5 5 0 0 0-4.2 2.3A4 4 0 0 0 6 15v1H2v-1a6 6 0 0 1 3.3-5.4A4 4 0 0 0 8 9a4 4 0 0 0-4-4 4 4 0 0 0-4 4 4 4 0 0 0 2.1 3.5A6 6 0 0 1 2 19Z" />
    </svg>
  );
}

function IconCommission() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
    </svg>
  );
}

function IconChart() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 19h16M7 16V9m5 7V5m5 11v-4" />
    </svg>
  );
}

export function AppLayout() {
  const { logout } = useAuth();
  const { me } = useAuthMe();
  const { theme, toggleTheme } = useTheme();
  const [collapsed, setCollapsed] = useState(false);

  const canSettings =
    me?.capabilities?.includes("users.read") ||
    me?.capabilities?.includes("users.manage") ||
    me?.capabilities?.includes("settings.read") ||
    me?.capabilities?.includes("settings.write");

  const navItems = useMemo<NavItem[]>(
    () => [
      { to: "/", label: "Painel", icon: <IconDashboard />, canSee: true },
      { to: "/vehicles", label: "Veículos", icon: <IconCar />, canSee: true },
      {
        to: "/employees",
        label: "Funcionários",
        icon: <IconPeople />,
        canSee: me?.capabilities?.includes("employees.read") === true,
      },
      {
        to: "/commissions",
        label: "Comissões",
        icon: <IconCommission />,
        canSee: me?.capabilities?.includes("commissions.view") === true,
      },
      {
        to: "/performance",
        label: "Performance",
        icon: <IconChart />,
        canSee: me?.capabilities?.includes("reports.view") === true,
      },
      { to: "/finance", label: "Financeiro", icon: <IconMoney />, canSee: true },
      {
        to: "/simulator",
        label: "Simulador",
        icon: <IconCalc />,
        canSee: me?.capabilities?.includes("simulator.use") === true,
      },
      { to: "/account/seguranca", label: "Segurança", icon: <IconShield />, canSee: true },
      { to: "/settings", label: "Configurações", icon: <IconSettings />, canSee: canSettings === true },
    ],
    [canSettings, me?.capabilities],
  );

  return (
    <div className={`app-shell-modern ${collapsed ? "is-collapsed" : ""}`}>
      <aside className="app-sidebar" aria-label="Menu principal">
        <div className="sidebar-head">
          <div className="brand">
            <img src="/logo-lojaparola.svg" alt="Logo Bee AutoProfit" className="brand-logo" />
            <div className="brand-text">
              <span className="brand-title">Bee AutoProfit</span>
              <span className="brand-sub">Operação e finanças</span>
            </div>
          </div>
          <button
            type="button"
            className="icon-btn sidebar-toggle"
            aria-label={collapsed ? "Expandir menu lateral" : "Recolher menu lateral"}
            data-tooltip={collapsed ? "Expandir menu" : "Recolher menu"}
            onClick={() => setCollapsed((v) => !v)}
          >
            <IconMenu />
          </button>
        </div>
        <nav className="sidebar-nav" aria-label="Navegação principal">
          {navItems
            .filter((item) => item.canSee)
            .map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) => `sidebar-link${isActive ? " active" : ""}`}
              >
                <span className="sidebar-link-icon">{item.icon}</span>
                <span className="sidebar-link-label">{item.label}</span>
              </NavLink>
            ))}
        </nav>
      </aside>

      <header className="app-topbar">
        <div className="topbar-left">
          <img src="/logo-lojaparola.svg" alt="" aria-hidden="true" className="brand-logo mobile-only" />
          <div className="topbar-title-group">
            <strong className="topbar-title">Bee AutoProfit</strong>
            <span className="topbar-sub">Gestão da loja</span>
          </div>
        </div>
        <div className="header-actions">
          <PwaInstallButton />
          <button
            type="button"
            className="icon-btn"
            onClick={toggleTheme}
            aria-label={theme === "light" ? "Ativar tema escuro" : "Ativar tema claro"}
            data-tooltip={theme === "light" ? "Ativar tema escuro" : "Ativar tema claro"}
          >
            {theme === "light" ? <IconMoon /> : <IconSun />}
          </button>
          <button
            type="button"
            className="icon-btn"
            onClick={logout}
            aria-label="Sair da conta"
            data-tooltip={me?.email ? `Sair (${me.email})` : "Sair"}
          >
            <IconLogout />
          </button>
        </div>
      </header>

      <main className="app-main-modern">
        <Outlet />
      </main>

      <nav className="bottom-nav" aria-label="Navegação rápida">
        {navItems
          .filter((item) => item.canSee)
          .map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) => `bottom-nav-link${isActive ? " active" : ""}`}
              aria-label={item.label}
            >
              <span className="bottom-nav-icon">{item.icon}</span>
              <span className="bottom-nav-label">{item.label}</span>
            </NavLink>
          ))}
      </nav>
    </div>
  );
}
