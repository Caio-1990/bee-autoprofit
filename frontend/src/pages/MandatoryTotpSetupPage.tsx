import { Navigate, useNavigate } from "react-router-dom";
import { TotpSetupWizard } from "../components/TotpSetupWizard";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";

export function MandatoryTotpSetupPage() {
  const { token, logout } = useAuth();
  const { me, refetch } = useAuthMe();
  const navigate = useNavigate();

  if (!token) {
    return <Navigate to="/login" replace />;
  }

  if (me === undefined) {
    return (
      <div className="login-page">
        <div className="login-card">
          <p className="muted">A carregar…</p>
        </div>
      </div>
    );
  }

  if (me === null) {
    return <Navigate to="/login" replace />;
  }

  if (me.force_2fa_setup !== true || me.totp_enabled === true) {
    return <Navigate to="/" replace />;
  }

  return (
    <div className="login-page">
      <div className="login-card" style={{ maxWidth: "32rem" }}>
        <h1 style={{ marginTop: 0 }}>Configuração obrigatória (2FA)</h1>
        <p className="muted">
          Por segurança, a sua conta tem de usar verificação em dois passos antes de aceder ao painel. Utilize Google
          Authenticator, Authy ou Microsoft Authenticator.
        </p>
        <TotpSetupWizard
          token={token}
          refetchMe={refetch}
          variant="mandatory"
          onMandatoryFinished={() => navigate("/", { replace: true })}
        />
        <p style={{ marginTop: "1.25rem", marginBottom: 0 }}>
          <button type="button" className="btn secondary btn-pill" onClick={logout}>
            Sair da sessão
          </button>
        </p>
      </div>
    </div>
  );
}
