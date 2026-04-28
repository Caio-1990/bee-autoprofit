import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { AuthCardBrand } from "../components/AuthCardBrand";
import { HelpTip } from "../components/HelpTip";
import { PwaInstallButton } from "../components/PwaInstallButton";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { navigateAfterAuth } from "../lib/postAuthNavigate";

type LoginResponse = {
  access_token: string;
  token_type: string;
  requires_2fa?: boolean;
  force_2fa_setup?: boolean;
};

type TokenResponse = {
  access_token: string;
  token_type: string;
  force_2fa_setup?: boolean;
};

export function LoginPage() {
  const { token, setToken } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [step2, setStep2] = useState(false);
  const [pendingToken, setPendingToken] = useState<string | null>(null);
  const [otpCode, setOtpCode] = useState("");

  if (token) {
    return <Navigate to="/" replace />;
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await apiJson<LoginResponse>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      if (res.requires_2fa === true) {
        setPendingToken(res.access_token);
        setStep2(true);
        setOtpCode("");
        return;
      }
      setToken(res.access_token);
      navigateAfterAuth(navigate, { force2faSetup: res.force_2fa_setup === true });
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Falha no login.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  async function onSubmit2fa(e: FormEvent) {
    e.preventDefault();
    if (!pendingToken) return;
    setError(null);
    setLoading(true);
    try {
      const res = await apiJson<TokenResponse>("/auth/login/2fa", {
        method: "POST",
        body: JSON.stringify({ pending_token: pendingToken, code: otpCode }),
      });
      setToken(res.access_token);
      setPendingToken(null);
      setStep2(false);
      navigateAfterAuth(navigate, { force2faSetup: res.force_2fa_setup === true });
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Código incorrecto.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <AuthCardBrand />
        <div className="login-card-top">
          <h1>Bee AutoProfit</h1>
          <PwaInstallButton compact />
        </div>
        <p className="muted">Inicie sessão para continuar.</p>
        {!step2 ? (
          <form onSubmit={onSubmit} className="form-stack">
            <label>
              E-mail
              <input
                type="email"
                autoComplete="username"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </label>
            <label>
              Palavra-passe
              <input
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </label>
            {error ? <p className="error">{error}</p> : null}
            <button type="submit" className="btn primary btn-pill" disabled={loading}>
              {loading ? "A entrar…" : "Entrar"}
            </button>
          </form>
        ) : (
          <form onSubmit={onSubmit2fa} className="form-stack">
            <p className="muted" style={{ marginTop: 0 }}>
              Introduza o código de 6 dígitos da aplicação autenticadora ou um código de recuperação.
            </p>
            <label>
              Código
              <input
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value.replace(/\s/g, ""))}
                autoComplete="one-time-code"
                required
              />
            </label>
            {error ? <p className="error">{error}</p> : null}
            <button type="submit" className="btn primary btn-pill" disabled={loading || otpCode.length < 6}>
              {loading ? "A verificar…" : "Confirmar"}
            </button>
            <button
              type="button"
              className="btn secondary btn-pill"
              disabled={loading}
              onClick={() => {
                setStep2(false);
                setPendingToken(null);
                setOtpCode("");
                setError(null);
              }}
            >
              Voltar
            </button>
          </form>
        )}
        <p className="muted dashboard-intro" style={{ marginTop: "1rem", marginBottom: 0 }}>
          <Link to="/recuperar-senha">Esqueci-me da palavra-passe</Link>
          <HelpTip label="Dois passos de verificação (2FA)">
            <span>
              Novas contas podem ter de configurar o 2FA no primeiro acesso. Depois, pode gerir TOTP em{" "}
              <strong>Segurança</strong> no menu. Utilize Google Authenticator, Authy ou Microsoft Authenticator.
            </span>
          </HelpTip>
        </p>
        <p className="muted" style={{ marginTop: "0.65rem", marginBottom: 0, fontSize: "0.82rem" }}>
          Novas contas e convites de loja são tratados pelo administrador — não há registo público a partir desta
          página.
        </p>
      </div>
    </div>
  );
}
