import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { apiJson, ApiError } from "../api/client";
import { useAuthMe } from "../hooks/useAuthMe";

const ROLES = [
  { value: "assistente", label: "Assistente (base: ver veículos e finanças)" },
  { value: "vendedor", label: "Vendedor" },
  { value: "gerente", label: "Gerente" },
  { value: "admin", label: "Administrador (só outro admin pode convidar)" },
] as const;

type InviteResponse = {
  email: string;
  expires_at: string;
  invite_url: string;
};

function buildOverrides(opts: {
  financeWrite: boolean;
  vehiclesWrite: boolean;
}): Record<string, boolean> | null {
  const o: Record<string, boolean> = {};
  if (opts.financeWrite) {
    o["finance.write"] = true;
  }
  if (opts.vehiclesWrite) {
    o["vehicles.write"] = true;
  }
  return Object.keys(o).length ? o : null;
}

export function TeamInvitePage() {
  const { me } = useAuthMe();
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<string>("assistente");
  const [vehicleScope, setVehicleScope] = useState<"all" | "assigned">("all");
  const [financeWrite, setFinanceWrite] = useState(true);
  const [vehiclesWrite, setVehiclesWrite] = useState(false);
  const [expiresDays, setExpiresDays] = useState(14);
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<InviteResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const canManage = me?.capabilities?.includes("users.manage") === true;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setDone(null);
    setLoading(true);
    try {
      const token = localStorage.getItem("bee-autoprofit-access-token");
      const overrides = buildOverrides({ financeWrite, vehiclesWrite });
      const body: Record<string, unknown> = {
        email: email.trim(),
        role,
        expires_in_days: expiresDays,
        note: note.trim() || null,
        permission_overrides: overrides,
      };
      if (role === "vendedor") {
        body.vehicle_scope = "assigned";
      } else {
        body.vehicle_scope = vehicleScope;
      }
      const res = await apiJson<InviteResponse>("/users/invites", {
        method: "POST",
        token,
        body: JSON.stringify(body),
      });
      setDone(res);
      setEmail("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Não foi possível criar o convite.");
    } finally {
      setLoading(false);
    }
  }

  if (me === undefined) {
    return (
      <div className="page-narrow">
        <p className="muted">A carregar…</p>
      </div>
    );
  }

  if (!canManage) {
    return (
      <div className="page-narrow">
        <h1>Convidar equipa</h1>
        <p className="muted">
          Apenas quem pode gerir a equipa da loja emite convites — normalmente o administrador.
        </p>
        <p>
          <Link to="/settings">Voltar às configurações</Link>
        </p>
      </div>
    );
  }

  return (
    <div className="page-narrow">
      <h1>Convidar equipa</h1>
      <p className="muted dashboard-intro">
        <span>Gere um convite com link seguro para a pessoa criar a conta com o e-mail indicado.</span>
        <HelpTip label="Como funciona o convite">
          <span>
            O convidado usa o link para definir a palavra-passe (sempre com o mesmo e-mail). O perfil base e as opções
            extra que marcar abaixo ficam associados à conta. Quando o envio automático por e-mail estiver disponível,
            poderá enviar o convite directamente da aplicação; até lá, partilhe o link manualmente.
          </span>
        </HelpTip>
      </p>

      <form onSubmit={onSubmit} className="form-stack" style={{ maxWidth: "32rem", marginTop: "1rem" }}>
        <label>
          E-mail do novo utilizador
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="off"
          />
        </label>

        <label>
          Perfil base
          <select value={role} onChange={(e) => setRole(e.target.value)} required>
            {ROLES.map((r) => (
              <option key={r.value} value={r.value}>
                {r.label}
              </option>
            ))}
          </select>
        </label>

        {role !== "vendedor" ? (
          <label>
            Âmbito de veículos
            <select value={vehicleScope} onChange={(e) => setVehicleScope(e.target.value as "all" | "assigned")}>
              <option value="all">Todos os veículos da loja</option>
              <option value="assigned">Apenas veículos atribuídos (típico vendedor)</option>
            </select>
          </label>
        ) : (
          <p className="muted">Vendedor: âmbito de veículos fica automaticamente em «atribuídos».</p>
        )}

        <fieldset className="form-stack" style={{ border: "1px solid var(--border, #334155)", padding: "0.75rem" }}>
          <legend>
            <span className="section-title-with-help" style={{ fontSize: "0.95rem", fontWeight: 700 }}>
              Permissões extra (sobre o perfil)
              <HelpTip label="Sobre permissões extra">
                <span>
                  As opções abaixo concedem capacidades adicionais em relação ao perfil base. Desmarque o que não
                  quiser. No futuro poderão existir opções mais finas; por agora, use o que faz sentido para o dia a dia
                  da loja.
                </span>
              </HelpTip>
            </span>
          </legend>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={financeWrite}
              onChange={(e) => setFinanceWrite(e.target.checked)}
            />
            <span>Pode lançar receitas e despesas no financeiro (inclui caixa, rateio, etc. que exijam escrita)</span>
          </label>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={vehiclesWrite}
              onChange={(e) => setVehiclesWrite(e.target.checked)}
            />
            <span>Pode alterar veículos (estados, cadastro)</span>
          </label>
        </fieldset>

        <label>
          Validade (dias)
          <input
            type="number"
            min={1}
            max={90}
            value={expiresDays}
            onChange={(e) => setExpiresDays(Number.parseInt(e.target.value, 10) || 14)}
          />
        </label>

        <label>
          Nota interna (opcional)
          <input value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} />
        </label>

        {error ? <p className="error">{error}</p> : null}

        <button type="submit" className="btn primary btn-pill" disabled={loading}>
          {loading ? "A gerar convite…" : "Gerar convite e link"}
        </button>
      </form>

      {done ? (
        <div className="form-stack" style={{ marginTop: "1.5rem", maxWidth: "40rem" }}>
          <h2>Convite criado</h2>
          <p className="muted">
            Envie este link a <strong>{done.email}</strong> (expira {new Date(done.expires_at).toLocaleString()}).
          </p>
          <label>
            Link
            <input readOnly value={done.invite_url} spellCheck={false} />
          </label>
          <button
            type="button"
            className="btn btn-pill"
            onClick={() => void navigator.clipboard.writeText(done.invite_url)}
          >
            Copiar link
          </button>
          <p className="muted dashboard-intro" style={{ fontSize: "0.85rem" }}>
            <span>Guarde ou copie o link e envie-o à pessoa convidada.</span>
            <HelpTip label="Envio do link">
              <span>
                Enquanto o envio automático por e-mail não estiver activo na sua instalação, o convite deve ser
                partilhado manualmente. Em ambientes de teste, o link pode também aparecer nos registos do servidor para
                apoio técnico.
              </span>
            </HelpTip>
          </p>
        </div>
      ) : null}

      <p style={{ marginTop: "1.5rem" }}>
        <Link to="/settings">← Configurações</Link>
        {" · "}
        <Link to="/">Painel</Link>
      </p>
    </div>
  );
}
