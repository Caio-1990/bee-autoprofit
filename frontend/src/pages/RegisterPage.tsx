import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { AuthCardBrand } from "../components/AuthCardBrand";
import { PwaInstallButton } from "../components/PwaInstallButton";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { navigateAfterAuth } from "../lib/postAuthNavigate";

type TokenResponse = {
  access_token: string;
  token_type: string;
  force_2fa_setup?: boolean;
};

type RegistrationStatus = {
  requires_invite: boolean;
};

type RegPolicy =
  | { status: "loading" }
  | { status: "ok"; requiresInvite: boolean }
  | { status: "error"; message: string };

export function RegisterPage() {
  const { token, setToken } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const inviteFromUrl = useMemo(() => searchParams.get("invite")?.trim() ?? "", [searchParams]);

  const [tenantName, setTenantName] = useState("");
  const [tenantCnpj, setTenantCnpj] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [inviteToken, setInviteToken] = useState(() => searchParams.get("invite") ?? "");
  const [policy, setPolicy] = useState<RegPolicy>({ status: "loading" });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (inviteFromUrl) {
      setInviteToken(inviteFromUrl);
    }
  }, [inviteFromUrl]);

  const loadRegistrationPolicy = useCallback(() => {
    setPolicy({ status: "loading" });
    let active = true;
    apiJson<RegistrationStatus>("/auth/registration-status")
      .then((r) => {
        if (active) {
          setPolicy({ status: "ok", requiresInvite: r.requires_invite });
        }
      })
      .catch((err: unknown) => {
        if (!active) {
          return;
        }
        const msg =
          err instanceof ApiError
            ? err.message
            : "Não foi possível contactar a API (URL/CORS/servidor).";
        setPolicy({ status: "error", message: msg });
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const cancel = loadRegistrationPolicy();
    return cancel;
  }, [loadRegistrationPolicy]);

  const policyOk = policy.status === "ok";
  const showInviteField =
    (policyOk && policy.requiresInvite) ||
    (policyOk && !policy.requiresInvite && inviteFromUrl.length > 0) ||
    policy.status === "error";

  const inviteRequired = policyOk && policy.requiresInvite;

  if (token) {
    return <Navigate to="/" replace />;
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const body: Record<string, string> = {
        tenant_name: tenantName.trim(),
        cnpj: tenantCnpj.trim(),
        email: email.trim(),
        password,
      };
      const tokenTrim = inviteToken.trim();
      if (tokenTrim) {
        body.invite_token = tokenTrim;
      }
      if (inviteRequired && !tokenTrim) {
        setError("Este servidor exige código de convite.");
        setLoading(false);
        return;
      }
      const res = await apiJson<TokenResponse>("/auth/register", {
        method: "POST",
        body: JSON.stringify(body),
      });
      setToken(res.access_token);
      navigateAfterAuth(navigate, { force2faSetup: res.force_2fa_setup === true });
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Falha no registo.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  let intro: string;
  if (policy.status === "loading") {
    intro = "A carregar política de registo…";
  } else if (policy.status === "error") {
    intro =
      "Não foi possível ler se o servidor exige convite. Verifique VITE_API_BASE_URL e CORS. " +
      "Se recebeu um link com ?invite=, pode colar o código abaixo e tentar registar.";
  } else if (policy.requiresInvite) {
    intro = "Utilize o convite enviado pela equipa (link ou código abaixo). O e-mail deve coincidir com o do convite.";
  } else {
    intro = "Crie a sua loja e a conta de administrador.";
  }

  const canSubmit = policy.status === "ok" || policy.status === "error";

  return (
    <div className="login-page">
      <div className="login-card">
        <AuthCardBrand />
        <div className="login-card-top">
          <h1>Bee AutoProfit</h1>
          <PwaInstallButton compact />
        </div>
        <p className="muted">{intro}</p>
        {policy.status === "error" ? (
          <>
            <p className="error" style={{ fontSize: "0.9rem", marginBottom: "0.5rem" }}>
              {policy.message}
            </p>
            <button type="button" className="btn btn-pill" onClick={loadRegistrationPolicy}>
              Tentar outra vez
            </button>
          </>
        ) : null}
        <form onSubmit={onSubmit} className="form-stack">
          {showInviteField ? (
            <label>
              {inviteRequired ? "Código do convite" : "Código do convite (se aplicável)"}
              <input
                type="text"
                autoComplete="off"
                spellCheck={false}
                value={inviteToken}
                onChange={(e) => setInviteToken(e.target.value)}
                required={inviteRequired}
                placeholder="Cole o código ou abra o link do e-mail"
              />
            </label>
          ) : null}
          <label>
            Nome da loja
            <input
              type="text"
              autoComplete="organization"
              value={tenantName}
              onChange={(e) => setTenantName(e.target.value)}
              required
              minLength={1}
              maxLength={255}
            />
          </label>
          <label>
            CNPJ da loja
            <input
              type="text"
              autoComplete="off"
              value={tenantCnpj}
              onChange={(e) => setTenantCnpj(e.target.value)}
              required
              minLength={14}
              maxLength={18}
              placeholder="00.000.000/0000-00"
            />
          </label>
          <label>
            E-mail (admin)
            <input
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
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
          {error ? <p className="error">{error}</p> : null}
          <button type="submit" className="btn primary btn-pill" disabled={loading || !canSubmit}>
            {loading ? "A criar conta…" : "Criar loja e entrar"}
          </button>
        </form>
        <p className="muted" style={{ marginTop: "1rem", marginBottom: 0 }}>
          Já tem conta? <Link to="/login">Iniciar sessão</Link>
          {" · "}
          <Link to="/superadmin/invites">Área superadmin</Link>
        </p>
      </div>
    </div>
  );
}
