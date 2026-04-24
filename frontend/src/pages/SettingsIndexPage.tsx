import { Link } from "react-router-dom";
import { useAuthMe } from "../hooks/useAuthMe";

export function SettingsIndexPage() {
  const { me } = useAuthMe();
  const canTeam = me?.capabilities?.includes("users.read") === true || me?.capabilities?.includes("users.manage") === true;
  const canInvite = me?.capabilities?.includes("users.manage") === true;
  const canSales = me?.capabilities?.includes("settings.read") === true || me?.capabilities?.includes("settings.write") === true;

  if (me === undefined) {
    return <p className="muted">A carregar…</p>;
  }

  if (!canTeam && !canInvite && !canSales) {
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
      </ul>
    </div>
  );
}
