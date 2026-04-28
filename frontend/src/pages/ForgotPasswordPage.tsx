import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { AuthCardBrand } from "../components/AuthCardBrand";
import { HelpTip } from "../components/HelpTip";
import { apiJson, ApiError } from "../api/client";

type ForgotResponse = { message: string };

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await apiJson<ForgotResponse>("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email: email.trim() }),
      });
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Não foi possível enviar o pedido.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <AuthCardBrand />
        <div className="login-card-top">
          <h1>Recuperar palavra-passe</h1>
        </div>
        <p className="muted dashboard-intro">
          <span>Indique o e-mail da sua conta.</span>
          <HelpTip label="Privacidade e prazos">
            <span>
              Por segurança, a mensagem de confirmação é a mesma quer o e-mail exista ou não. Se existir conta, recebe
              um link para definir uma nova palavra-passe; o link tem validade limitada.
            </span>
          </HelpTip>
        </p>
        {done ? (
          <p className="muted" role="status">
            Se existir uma conta com este e-mail, receberá em breve instruções para redefinir a palavra-passe.
          </p>
        ) : (
          <form onSubmit={(ev) => void onSubmit(ev)} className="form-stack">
            <label>
              E-mail
              <input
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </label>
            {error ? <p className="error">{error}</p> : null}
            <button type="submit" className="btn primary btn-pill" disabled={loading}>
              {loading ? "A enviar…" : "Enviar instruções"}
            </button>
          </form>
        )}
        <p className="muted" style={{ marginTop: "1rem", marginBottom: 0 }}>
          <Link to="/login">← Voltar ao início de sessão</Link>
        </p>
      </div>
    </div>
  );
}
