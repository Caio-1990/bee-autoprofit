import { useMemo, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AuthCardBrand } from "../components/AuthCardBrand";
import { HelpTip } from "../components/HelpTip";
import { apiJson, ApiError } from "../api/client";

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const tokenFromUrl = useMemo(() => (params.get("token") ?? "").trim(), [params]);

  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("A palavra-passe deve ter pelo menos 8 caracteres.");
      return;
    }
    if (password !== password2) {
      setError("As palavras-passe não coincidem.");
      return;
    }
    if (!tokenFromUrl) {
      setError("Link inválido ou incompleto. Peça um novo e-mail de recuperação.");
      return;
    }
    setLoading(true);
    try {
      await apiJson<null>("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token: tokenFromUrl, new_password: password }),
      });
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Não foi possível redefinir a palavra-passe.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <AuthCardBrand />
        <div className="login-card-top">
          <h1>Nova palavra-passe</h1>
        </div>
        {!tokenFromUrl && !done ? (
          <p className="error">Falta o token no link. Abra o endereço completo enviado por e-mail.</p>
        ) : null}
        {done ? (
          <p className="muted" role="status">
            Palavra-passe atualizada. Pode{" "}
            <Link to="/login">
              <strong>iniciar sessão</strong>
            </Link>{" "}
            com a nova palavra-passe.
          </p>
        ) : (
          <form onSubmit={(ev) => void onSubmit(ev)} className="form-stack">
            <p className="muted dashboard-intro">
              <span>Escolha uma palavra-passe forte.</span>
              <HelpTip label="Boas práticas">
                <span>Use letras, números e símbolos. Evite reutilizar a mesma palavra-passe de outros serviços.</span>
              </HelpTip>
            </p>
            <label>
              Nova palavra-passe
              <input
                type="password"
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                minLength={8}
                required
              />
            </label>
            <label>
              Confirmar palavra-passe
              <input
                type="password"
                autoComplete="new-password"
                value={password2}
                onChange={(e) => setPassword2(e.target.value)}
                minLength={8}
                required
              />
            </label>
            {error ? <p className="error">{error}</p> : null}
            <button type="submit" className="btn primary btn-pill" disabled={loading || !tokenFromUrl}>
              {loading ? "A guardar…" : "Guardar nova palavra-passe"}
            </button>
          </form>
        )}
        <p className="muted" style={{ marginTop: "1rem", marginBottom: 0 }}>
          <Link to="/login">← Início de sessão</Link>
        </p>
      </div>
    </div>
  );
}
