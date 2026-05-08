import { Link } from "react-router-dom";
import { useAuthMe } from "../hooks/useAuthMe";

export function SettingsIndexPage() {
  const { me } = useAuthMe();
  const canTeam = me?.capabilities?.includes("users.read") === true || me?.capabilities?.includes("users.manage") === true;
  const canInvite = me?.capabilities?.includes("users.manage") === true;
  const canSales = me?.capabilities?.includes("settings.read") === true || me?.capabilities?.includes("settings.write") === true;
  const canBankAccounts = me?.capabilities?.includes("finance.read") === true;
  const canIntegrations =
    me?.capabilities?.includes("integrations.manage") === true && me?.tenant_crm_integration_enabled === true;

  if (me === undefined) {
    return <p className="muted">A carregar…</p>;
  }

  if (!canTeam && !canInvite && !canSales && !canBankAccounts && !canIntegrations) {
    return (
      <>
        <p className="muted">Não tem permissões para aceder às configurações da loja.</p>
        <p>
          <Link to="/">← Painel</Link>
        </p>
      </>
    );
  }

  return (
    <div className="settings-hub">
      <p className="muted">Escolha uma secção:</p>
      <ul className="settings-hub-list">
        {canTeam ? (
          <li>
            <Link to="/settings/team" className="settings-hub-card">
              <strong>Equipa</strong>
              <span className="muted">Ver utilizadores e permissões</span>
            </Link>
          </li>
        ) : null}
        {canInvite ? (
          <li>
            <Link to="/settings/invite" className="settings-hub-card">
              <strong>Convidar equipa</strong>
              <span className="muted">Enviar convite por e-mail com perfil e permissões</span>
            </Link>
          </li>
        ) : null}
        {canSales ? (
          <li>
            <Link to="/settings/sales" className="settings-hub-card">
              <strong>Metas e comissões</strong>
              <span className="muted">Metas mensais de receita e lucro; percentagens de comissão</span>
            </Link>
          </li>
        ) : null}
        {canBankAccounts ? (
          <li>
            <Link to="/settings/bank-accounts" className="settings-hub-card">
              <strong>Contas bancárias</strong>
              <span className="muted">Cadastro de contas e caixas por banco</span>
            </Link>
          </li>
        ) : null}
        {canIntegrations ? (
          <li>
            <Link to="/settings/integrations" className="settings-hub-card">
              <strong>Integrações (Revendamais)</strong>
              <span className="muted">URL do XML, sincronização e histórico</span>
            </Link>
          </li>
        ) : null}
      </ul>
    </div>
  );
}
