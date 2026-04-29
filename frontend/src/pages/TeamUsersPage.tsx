import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { apiJson, ApiError } from "../api/client";
import { useAuthMe } from "../hooks/useAuthMe";
import type { TenantUser } from "../types/tenantUser";

const CAP_DEFS: { id: string; label: string }[] = [
  { id: "users.read", label: "Utilizadores — ver" },
  { id: "users.manage", label: "Utilizadores — gerir" },
  { id: "vehicles.read", label: "Veículos — ver" },
  { id: "vehicles.write", label: "Veículos — editar" },
  { id: "finance.read", label: "Financeiro — ver" },
  { id: "finance.write", label: "Financeiro — lançar / alterar" },
  { id: "settings.read", label: "Definições — ver" },
  { id: "settings.write", label: "Definições — alterar" },
  { id: "simulator.use", label: "Simulador — Permite usar a ferramenta de simulação de vendas" },
];

const ROLE_DEFAULTS: Record<string, Set<string>> = {
  admin: new Set(CAP_DEFS.map((c) => c.id)),
  gerente: new Set([
    "users.read",
    "vehicles.read",
    "vehicles.write",
    "finance.read",
    "finance.write",
    "settings.read",
    "simulator.use",
  ]),
  vendedor: new Set(["vehicles.read", "vehicles.write", "finance.read", "simulator.use"]),
  assistente: new Set(["vehicles.read", "finance.read"]),
};

function defaultsForRole(role: string): Set<string> {
  return new Set(ROLE_DEFAULTS[role] ?? ROLE_DEFAULTS.assistente);
}

function buildOverrides(role: string, selected: Set<string>): Record<string, boolean> | null {
  const base = defaultsForRole(role);
  const out: Record<string, boolean> = {};
  for (const c of CAP_DEFS) {
    const want = selected.has(c.id);
    const def = base.has(c.id);
    if (want !== def) {
      out[c.id] = want;
    }
  }
  return Object.keys(out).length ? out : null;
}

export function TeamUsersPage() {
  const { me } = useAuthMe();
  const [rows, setRows] = useState<TenantUser[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editRole, setEditRole] = useState("assistente");
  const [editScope, setEditScope] = useState<"all" | "assigned">("all");
  const [editCaps, setEditCaps] = useState<Set<string>>(() => new Set());
  const [editActive, setEditActive] = useState(true);
  const [saveErr, setSaveErr] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const canRead = me?.capabilities?.includes("users.read") === true;
  const canManage = me?.capabilities?.includes("users.manage") === true;

  const load = useCallback(async () => {
    setErr(null);
    const token = localStorage.getItem("bee-autoprofit-access-token");
    try {
      const list = await apiJson<TenantUser[]>("/users", { token });
      setRows(list);
    } catch (e) {
      setRows(null);
      setErr(e instanceof ApiError ? e.message : "Não foi possível carregar a equipa.");
    }
  }, []);

  useEffect(() => {
    if (canRead) {
      void load();
    }
  }, [canRead, load]);

  const editing = useMemo(
    () => (editingId && rows ? rows.find((r) => r.id === editingId) : null),
    [editingId, rows],
  );

  function openEdit(u: TenantUser) {
    setEditingId(u.id);
    setEditRole(u.role);
    setEditScope(u.vehicle_scope === "assigned" ? "assigned" : "all");
    setEditCaps(new Set(u.capabilities));
    setEditActive(u.is_active);
    setSaveErr(null);
  }

  function closeEdit() {
    setEditingId(null);
    setSaveErr(null);
  }

  async function saveEdit() {
    if (!editingId || !canManage) {
      return;
    }
    setSaveErr(null);
    setSaving(true);
    const token = localStorage.getItem("bee-autoprofit-access-token");
    const overrides = buildOverrides(editRole, editCaps);
    const body: Record<string, unknown> = {
      role: editRole,
      is_active: editActive,
      permission_overrides: overrides,
    };
    if (editRole === "vendedor") {
      body.vehicle_scope = "assigned";
    } else {
      body.vehicle_scope = editScope;
    }
    try {
      await apiJson<TenantUser>(`/users/${editingId}`, {
        method: "PATCH",
        token,
        body: JSON.stringify(body),
      });
      await load();
      closeEdit();
    } catch (e) {
      setSaveErr(e instanceof ApiError ? e.message : "Não foi possível guardar.");
    } finally {
      setSaving(false);
    }
  }

  function toggleCap(id: string) {
    setEditCaps((prev) => {
      const n = new Set(prev);
      if (n.has(id)) {
        n.delete(id);
      } else {
        n.add(id);
      }
      return n;
    });
  }

  if (me === undefined) {
    return (
      <div className="page-narrow">
        <p className="muted">A carregar…</p>
      </div>
    );
  }

  if (!canRead) {
    return (
      <div className="page-narrow">
        <h1>Equipa</h1>
        <p className="muted">Sem permissão para ver utilizadores da loja.</p>
        <Link to="/settings">← Configurações</Link>
      </div>
    );
  }

  return (
    <div className="page-narrow">
      <h1>Equipa</h1>
      <p className="muted dashboard-intro">
        <span>Lista de utilizadores e o que cada um pode fazer na aplicação.</span>
        <HelpTip label="Permissões e edição">
          <span>
            As capacidades mostradas são as efectivas (perfil mais ajustes individuais). Quem pode gerir a equipa pode
            alterar perfil, âmbito de veículos e permissões em relação ao mapa do perfil base.
          </span>
        </HelpTip>
      </p>
      <p>
        <Link to="/settings/invite">Convidar por e-mail</Link>
        {" · "}
        <Link to="/settings">Configurações</Link>
        {" · "}
        <Link to="/">Painel</Link>
      </p>

      {err ? <p className="error">{err}</p> : null}

      {rows ? (
        <div className="data-table-wrap" style={{ marginTop: "1rem" }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>E-mail</th>
                <th>Perfil</th>
                <th>Âmbito veículos</th>
                <th>Capacidades</th>
                <th>Activo</th>
                {canManage ? <th /> : null}
              </tr>
            </thead>
            <tbody>
              {rows.map((u) => (
                <tr key={u.id}>
                  <td>{u.email}</td>
                  <td>{u.role}</td>
                  <td>{u.vehicle_scope}</td>
                  <td>
                    <span className="muted" style={{ fontSize: "0.78rem" }}>
                      {u.capabilities.join(", ")}
                    </span>
                  </td>
                  <td>{u.is_active ? "sim" : "não"}</td>
                  {canManage ? (
                    <td>
                      <button type="button" className="btn btn-sm btn-pill" onClick={() => openEdit(u)}>
                        Editar
                      </button>
                    </td>
                  ) : null}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : !err ? (
        <p className="muted">A carregar…</p>
      ) : null}

      {editing && canManage ? (
        <div
          className="form-stack"
          style={{
            marginTop: "1.5rem",
            padding: "1rem",
            border: "1px solid var(--border, #334155)",
            borderRadius: "8px",
            maxWidth: "36rem",
          }}
        >
          <h2 style={{ marginTop: 0 }}>Editar {editing.email}</h2>

          <label>
            Perfil
            <select value={editRole} onChange={(e) => setEditRole(e.target.value)}>
              <option value="assistente">assistente</option>
              <option value="vendedor">vendedor</option>
              <option value="gerente">gerente</option>
              <option value="admin">admin</option>
            </select>
          </label>

          {editRole !== "vendedor" ? (
            <label>
              Âmbito de veículos
              <select value={editScope} onChange={(e) => setEditScope(e.target.value as "all" | "assigned")}>
                <option value="all">Todos (loja)</option>
                <option value="assigned">Só atribuídos</option>
              </select>
            </label>
          ) : (
            <p className="muted">Vendedor: o âmbito de veículos fica só nos atribuídos ao guardar.</p>
          )}

          <fieldset style={{ border: "1px solid var(--border)", padding: "0.75rem" }}>
            <legend>
              <span className="section-title-with-help" style={{ fontSize: "0.95rem", fontWeight: 700 }}>
                Capacidades (checklist)
                <HelpTip label="Como as alterações são guardadas">
                  <span>
                    Marcado significa permitido. Quando altera em relação ao perfil base, a diferença fica guardada como
                    ajuste individual deste utilizador.
                  </span>
                </HelpTip>
              </span>
            </legend>
            {CAP_DEFS.map((c) => (
              <label key={c.id} className="checkbox-row" style={{ marginBottom: "0.35rem" }}>
                <input
                  type="checkbox"
                  checked={editCaps.has(c.id)}
                  onChange={() => toggleCap(c.id)}
                />
                <span>{c.label}</span>
              </label>
            ))}
          </fieldset>

          <label className="checkbox-row">
            <input type="checkbox" checked={editActive} onChange={(e) => setEditActive(e.target.checked)} />
            <span>Conta activa</span>
          </label>

          {saveErr ? <p className="error">{saveErr}</p> : null}

          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            <button type="button" className="btn primary btn-pill" disabled={saving} onClick={() => void saveEdit()}>
              {saving ? "A guardar…" : "Guardar"}
            </button>
            <button type="button" className="btn btn-pill" onClick={closeEdit} disabled={saving}>
              Cancelar
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
