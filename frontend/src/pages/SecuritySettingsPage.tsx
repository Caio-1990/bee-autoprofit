import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { TotpSetupWizard } from "../components/TotpSetupWizard";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";

export function SecuritySettingsPage() {
  const { token } = useAuth();
  const { me, refetch } = useAuthMe();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [disablePassword, setDisablePassword] = useState("");
  const [disableCode, setDisableCode] = useState("");

  async function onDisable(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    setError(null);
    setBusy(true);
    try {
      await apiJson<unknown>("/auth/me/totp/disable", {
        method: "POST",
        token,
        body: JSON.stringify({ password: disablePassword, code: disableCode }),
      });
      setDisablePassword("");
      setDisableCode("");
      refetch();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Não foi possível desactivar.");
    } finally {
      setBusy(false);
    }
  }

  if (me === undefined) {
    return <p className="muted">A carregar…</p>;
  }
  if (me === null) {
    return (
      <p className="muted">
        Sessão inválida. <Link to="/login">Iniciar sessão</Link>
      </p>
    );
  }

  return (
    <div className="settings-hub" style={{ maxWidth: "40rem" }}>
      <p>
        <Link to="/">← Painel</Link>
      </p>
      <h2 style={{ marginTop: 0 }}>Segurança da conta</h2>
      <p className="muted">
        Verificação em dois passos (2FA) com TOTP — compatível com Google Authenticator, Authy e Microsoft
        Authenticator.
      </p>

      {error ? <p className="error">{error}</p> : null}

      {me.totp_enabled ? (
        <section style={{ marginTop: "1.5rem" }}>
          <p>
            <strong>2FA activo.</strong> Ser-lhe-á pedido um código de 6 dígitos ao iniciar sessão.
          </p>
          <form onSubmit={onDisable} className="form-stack" style={{ marginTop: "1rem" }}>
            <p className="muted" style={{ margin: 0 }}>
              Para desactivar, confirme a palavra-passe e um código da aplicação autenticadora ou um código de
              recuperação.
            </p>
            <label>
              Palavra-passe
              <input
                type="password"
                autoComplete="current-password"
                value={disablePassword}
                onChange={(e) => setDisablePassword(e.target.value)}
                required
              />
            </label>
            <label>
              Código TOTP ou de recuperação
              <input
                value={disableCode}
                onChange={(e) => setDisableCode(e.target.value)}
                autoComplete="one-time-code"
                required
              />
            </label>
            <button type="submit" className="btn secondary btn-pill" disabled={busy}>
              {busy ? "A processar…" : "Desactivar 2FA"}
            </button>
          </form>
        </section>
      ) : (
        <section style={{ marginTop: "1.5rem" }}>
          <h3 style={{ fontSize: "1.05rem", margin: "0 0 0.75rem" }}>Activar 2FA</h3>
          {token ? <TotpSetupWizard token={token} refetchMe={refetch} variant="settings" /> : null}
        </section>
      )}
    </div>
  );
}
