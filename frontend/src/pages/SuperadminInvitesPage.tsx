import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { PwaInstallButton } from "../components/PwaInstallButton";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";

type CreateInviteResponse = {
  invite_token: string;
  expires_at: string;
  tenant_name: string;
  tenant_cnpj: string;
  email: string;
  enable_crm_integration: boolean;
  register_path?: string;
};

export function SuperadminInvitesPage() {
  const { token } = useAuth();
  const { me } = useAuthMe();
  const canManage = me?.capabilities?.includes("superadmin.manage") === true;

  const [secret, setSecret] = useState("");
  const [tenantName, setTenantName] = useState("");
  const [tenantCnpj, setTenantCnpj] = useState("");
  const [email, setEmail] = useState("");
  const [expiresInDays, setExpiresInDays] = useState(14);
  const [enableCrmIntegration, setEnableCrmIntegration] = useState(false);
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<CreateInviteResponse | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);
    if (!token) {
      setError("Inicie sessão com utilizador superadmin para emitir convites.");
      return;
    }
    setLoading(true);
    try {
      const headers = new Headers();
      if (secret.trim()) {
        headers.set("X-Bee-Superadmin-Secret", secret.trim());
      }
      const res = await apiJson<CreateInviteResponse>(
        "/superadmin/registration-invites",
        {
          method: "POST",
          token,
          headers,
          body: JSON.stringify({
            tenant_name: tenantName.trim(),
            tenant_cnpj: tenantCnpj.trim(),
            email: email.trim(),
            enable_crm_integration: enableCrmIntegration,
            expires_in_days: expiresInDays,
            note: note.trim() || null,
          }),
        },
      );
      setResult(res);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Falha ao emitir convite. Verifique as permissões do utilizador.",
      );
    } finally {
      setLoading(false);
    }
  }

  const inviteLink =
    result != null
      ? `${window.location.origin.replace(/\/$/, "")}${result.register_path ?? "/register?invite="}${encodeURIComponent(result.invite_token)}`
      : null;

  if (!token) {
    return (
      <div className="login-page">
        <div className="login-card">
          <h1>Convites de registo</h1>
          <p className="muted">Inicie sessão com o seu utilizador superadmin para emitir convites.</p>
          <p className="muted" style={{ marginBottom: 0 }}>
            <Link to="/login">Ir para login</Link>
          </p>
        </div>
      </div>
    );
  }

  if (me === undefined) {
    return (
      <div className="login-page">
        <div className="login-card">
          <p className="muted">A validar permissões…</p>
        </div>
      </div>
    );
  }

  if (!canManage) {
    return (
      <div className="login-page">
        <div className="login-card">
          <h1>Convites de registo</h1>
          <p className="muted">Este utilizador não tem permissão de superadmin.</p>
          <p className="muted" style={{ marginBottom: 0 }}>
            <Link to="/">Voltar ao painel</Link>
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-card-top">
          <h1>Convites de registo</h1>
          <PwaInstallButton compact />
        </div>
        <p className="muted dashboard-intro">
          <span>Área restrita para emitir convites de registo de loja.</span>
          <HelpTip label="Segurança do segredo">
            <span>
              O acesso é controlado por sessão de superadmin. Se o servidor tiver um segredo extra configurado, preencha
              abaixo para segunda camada de proteção.
            </span>
          </HelpTip>
        </p>
        <form onSubmit={onSubmit} className="form-stack">
          <label>
            Segredo adicional (opcional)
            <input
              type="password"
              autoComplete="off"
              value={secret}
              onChange={(e) => setSecret(e.target.value)}
              placeholder="Chave fornecida pela equipa técnica"
            />
          </label>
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
              placeholder="00.000.000/0000-00"
              minLength={14}
              maxLength={18}
            />
          </label>
          <label>
            E-mail do futuro administrador
            <input
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
          <label>
            Validade (dias)
            <input
              type="number"
              min={1}
              max={90}
              value={expiresInDays}
              onChange={(e) => setExpiresInDays(Number.parseInt(e.target.value, 10) || 14)}
              required
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={enableCrmIntegration}
              onChange={(e) => setEnableCrmIntegration(e.target.checked)}
            />{" "}
            Habilitar integração com CRM para esta loja
          </label>
          <label>
            Nota interna (opcional)
            <input
              type="text"
              maxLength={500}
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Ex.: contrato #123"
            />
          </label>
          {error ? <p className="error">{error}</p> : null}
          <button type="submit" className="btn primary btn-pill" disabled={loading}>
            {loading ? "A emitir…" : "Emitir convite"}
          </button>
        </form>

        {result != null && inviteLink != null ? (
          <div className="form-stack" style={{ marginTop: "1.25rem" }}>
            <p className="muted" style={{ marginBottom: 0 }}>
              Loja <strong>{result.tenant_name}</strong> ({result.tenant_cnpj}) · admin{" "}
              <strong>{result.email}</strong> · expira{" "}
              {new Date(result.expires_at).toLocaleString()} · CRM{" "}
              <strong>{result.enable_crm_integration ? "ativado" : "desativado"}</strong>
            </p>
            <label>
              Link para enviar ao cliente
              <input readOnly value={inviteLink} spellCheck={false} />
            </label>
            <button
              type="button"
              className="btn btn-pill"
              onClick={() => void navigator.clipboard.writeText(inviteLink)}
            >
              Copiar link
            </button>
            <p className="muted" style={{ fontSize: "0.85rem", marginBottom: 0 }}>
              O registo tem de usar <strong>o mesmo e-mail</strong> que indicou acima.
            </p>
          </div>
        ) : null}

        <p className="muted" style={{ marginTop: "1rem", marginBottom: 0 }}>
          <Link to="/login">Iniciar sessão</Link>
          {" · "}
          <Link to="/register">Página de registo</Link>
        </p>
      </div>
    </div>
  );
}
