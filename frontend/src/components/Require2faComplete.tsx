import { Navigate, Outlet } from "react-router-dom";
import { useAuthMe } from "../hooks/useAuthMe";

const SETUP_PATH = "/account/seguranca/setup-obrigatorio";

/**
 * Redirecciona para configuração obrigatória de 2FA quando `force_2fa_setup` e TOTP ainda inactivo.
 * A rota `SETUP_PATH` fica fora deste wrapper.
 */
export function Require2faComplete() {
  const { me } = useAuthMe();

  if (me === undefined) {
    return (
      <div className="login-page">
        <div className="login-card">
          <p className="muted">A carregar a sua sessão…</p>
        </div>
      </div>
    );
  }

  if (me === null) {
    return <Navigate to="/login" replace />;
  }

  if (me.force_2fa_setup === true && me.totp_enabled !== true) {
    return <Navigate to={SETUP_PATH} replace />;
  }

  return <Outlet />;
}
