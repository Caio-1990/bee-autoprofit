import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { navigateAfterAuth } from "../lib/postAuthNavigate";

type Preview = {
  email_masked: string;
  tenant_name: string;
  role: string;
  expires_at: string;
};

type TokenResponse = {
  access_token: string;
  token_type: string;
  force_2fa_setup?: boolean;
};

export function AcceptEmployeeInvitePage() {
  const { token, setToken } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const rawToken = searchParams.get("token")?.trim() ?? "";

  const [preview, setPreview] = useState<Preview | null>(null);
  const [previewErr, setPreviewErr] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!rawToken) {
      setPreviewErr("Link inválido: falta o parâmetro token.");
      return;
    }
    let active = true;
    apiJson<Preview>(`/auth/tenant-invite/preview?token=${encodeURIComponent(rawToken)}`)
      .then((p) => {
        if (active) {
          setPreview(p);
        }
      })
      .catch((e) => {
        if (active) {
          setPreviewErr(e instanceof ApiError ? e.message : "Convite inválido ou expirado.");
        }
      });
    return () => {
      active = false;
    };
  }, [rawToken]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (password !== password2) {
      setError("As palavras-passe não coincidem.");
      return;
    }
    setLoading(true);
    try {
      const res = await apiJson<TokenResponse>("/auth/accept-tenant-invite", {
        method: "POST",
        body: JSON.stringify({ token: rawToken, password }),
      });
      setToken(res.access_token);
      navigateAfterAuth(navigate, { force2faSetup: res.force_2fa_setup === true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Não foi possível concluir o registo.");
    } finally {
      setLoading(false);
    }
  }

  if (token) {
    return (
      <div className="login-page">
        <div className="login-card">
          <p>Já tem sessão iniciada.</p>
          <Link to="/">Ir para o painel</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <h1>Juntar-se à equipa</h1>
        {previewErr ? <p className="error">{previewErr}</p> : null}
        {!previewErr && !preview ? <p className="muted">A validar convite…</p> : null}
        {preview ? (
          <>
            <p className="muted">
              Loja: <strong>{preview.tenant_name}</strong>
              <br />
              E-mail: <strong>{preview.email_masked}</strong> · perfil: <strong>{preview.role}</strong>
              <br />
              Expira: {new Date(preview.expires_at).toLocaleString()}
            </p>
            <p className="muted" style={{ fontSize: "0.85rem" }}>
              A conta será criada com o e-mail do convite. Depois inicie sessão com esse e-mail e a palavra-passe que
              definir abaixo.
            </p>
            <form onSubmit={onSubmit} className="form-stack">
              <label>
                Palavra-passe (mín. 8 caracteres)
                <input
                  type="password"
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  minLength={8}
                  maxLength={128}
                />
              </label>
              <label>
                Confirmar palavra-passe
                <input
                  type="password"
                  autoComplete="new-password"
                  value={password2}
                  onChange={(e) => setPassword2(e.target.value)}
                  required
                  minLength={8}
                  maxLength={128}
                />
              </label>
              {error ? <p className="error">{error}</p> : null}
              <button type="submit" className="btn primary btn-pill" disabled={loading}>
                {loading ? "A criar conta…" : "Criar conta e entrar"}
              </button>
            </form>
          </>
        ) : null}
        <p className="muted" style={{ marginTop: "1rem", marginBottom: 0 }}>
          <Link to="/login">Já tem conta? Iniciar sessão</Link>
        </p>
      </div>
    </div>
  );
}
