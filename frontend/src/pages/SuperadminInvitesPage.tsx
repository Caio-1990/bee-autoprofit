import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { PwaInstallButton } from "../components/PwaInstallButton";
import { apiJson, ApiError } from "../api/client";

type CreateInviteResponse = {
  invite_token: string;
  expires_at: string;
  email: string;
  register_path?: string;
};

export function SuperadminInvitesPage() {
  const [secret, setSecret] = useState("");
  const [email, setEmail] = useState("");
  const [expiresInDays, setExpiresInDays] = useState(14);
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<CreateInviteResponse | null>(null);

  const registerBase = `${window.location.origin.replace(/\/$/, "")}/register`;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);
    if (!secret.trim()) {
      setError("Indique o segredo de superadmin (cabeçalho X-Bee-Superadmin-Secret no servidor).");
      return;
    }
    setLoading(true);
    try {
      const headers = new Headers();
      headers.set("X-Bee-Superadmin-Secret", secret.trim());
      const res = await apiJson<CreateInviteResponse>(
        "/superadmin/registration-invites",
        {
          method: "POST",
          headers,
          body: JSON.stringify({
            email: email.trim(),
            expires_in_days: expiresInDays,
            note: note.trim() || null,
          }),
        },
      );
      setResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Falha ao emitir convite.");
    } finally {
      setLoading(false);
    }
  }

  const inviteLink =
    result != null
      ? `${registerBase}?invite=${encodeURIComponent(result.invite_token)}`
      : null;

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
              O segredo deve coincidir com o valor configurado no servidor para esta função. Não fica guardado no
              browser — só é enviado quando submete o formulário.
            </span>
          </HelpTip>
        </p>
        <form onSubmit={onSubmit} className="form-stack">
          <label>
            Segredo superadmin
            <input
              type="password"
              autoComplete="off"
              value={secret}
              onChange={(e) => setSecret(e.target.value)}
              placeholder="Chave fornecida pela equipa técnica"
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
              Convite para <strong>{result.email}</strong> · expira{" "}
              {new Date(result.expires_at).toLocaleString()}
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
