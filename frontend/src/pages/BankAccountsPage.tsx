import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import type { BankAccount, BankCatalogItem } from "../types/finance";

type BankAccountForm = {
  bank_code: string;
  bank_name: string;
  branch: string;
  account_number: string;
  account_type: string;
  nickname: string;
};

const ACCOUNT_TYPES = [
  { value: "corrente", label: "Conta corrente" },
  { value: "poupanca", label: "Conta poupança" },
  { value: "caixa_fisico", label: "Caixa físico" },
];

function emptyForm(): BankAccountForm {
  return {
    bank_code: "",
    bank_name: "",
    branch: "",
    account_number: "",
    account_type: "corrente",
    nickname: "",
  };
}

export function BankAccountsPage() {
  const { token } = useAuth();
  const { me } = useAuthMe();
  const canRead = me?.capabilities?.includes("finance.read") === true;
  const canManage = me?.capabilities?.includes("finance.cash_registers.manage") === true;

  const [catalog, setCatalog] = useState<BankCatalogItem[]>([]);
  const [rows, setRows] = useState<BankAccount[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<BankAccount | null>(null);
  const [form, setForm] = useState<BankAccountForm>(emptyForm);

  const catalogByCode = useMemo(() => new Map(catalog.map((c) => [c.bank_code ?? "", c])), [catalog]);

  const load = useCallback(async () => {
    if (!token || !canRead) {
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [list, cat] = await Promise.all([
        apiJson<BankAccount[]>("/finance/bank-accounts?include_inactive=true", { token }),
        apiJson<BankCatalogItem[]>("/finance/bank-accounts/catalog", { token }),
      ]);
      setRows(list);
      setCatalog(cat);
    } catch (e) {
      setRows(null);
      setError(e instanceof ApiError ? e.message : "Não foi possível carregar contas bancárias.");
    } finally {
      setLoading(false);
    }
  }, [token, canRead]);

  useEffect(() => {
    void load();
  }, [load]);

  function startCreate() {
    setEditing(null);
    setForm(emptyForm());
    setSaveError(null);
    setShowForm(true);
  }

  function startEdit(row: BankAccount) {
    setEditing(row);
    setForm({
      bank_code: row.bank_code ?? "",
      bank_name: row.bank_name,
      branch: row.branch ?? "",
      account_number: row.account_number ?? "",
      account_type: row.account_type,
      nickname: row.nickname,
    });
    setSaveError(null);
    setShowForm(true);
  }

  async function onSubmit(ev: React.FormEvent) {
    ev.preventDefault();
    if (!token || !canManage) {
      return;
    }
    setSaving(true);
    setSaveError(null);
    try {
      const payload = {
        bank_code: form.bank_code.trim() || null,
        bank_name: form.bank_name.trim(),
        branch: form.branch.trim() || null,
        account_number: form.account_number.trim() || null,
        account_type: form.account_type,
        nickname: form.nickname.trim(),
      };
      if (!payload.bank_name || !payload.nickname) {
        throw new Error("Banco e apelido são obrigatórios.");
      }
      if (editing) {
        await apiJson<BankAccount>(`/finance/bank-accounts/${editing.id}`, {
          method: "PATCH",
          token,
          body: JSON.stringify(payload),
        });
      } else {
        await apiJson<BankAccount>("/finance/bank-accounts", {
          method: "POST",
          token,
          body: JSON.stringify(payload),
        });
      }
      setShowForm(false);
      setEditing(null);
      setForm(emptyForm());
      await load();
    } catch (e) {
      setSaveError(e instanceof ApiError ? e.message : e instanceof Error ? e.message : "Falha ao guardar.");
    } finally {
      setSaving(false);
    }
  }

  async function onDeactivate(row: BankAccount) {
    if (!token || !canManage) {
      return;
    }
    if (!window.confirm(`Desativar a conta "${row.nickname}"?`)) {
      return;
    }
    try {
      await apiJson(`/finance/bank-accounts/${row.id}`, {
        method: "DELETE",
        token,
      });
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Falha ao desativar conta.");
    }
  }

  if (me === undefined) {
    return <p className="muted">A carregar…</p>;
  }

  if (!canRead) {
    return (
      <>
        <h2 style={{ marginTop: 0 }}>Contas bancárias</h2>
        <p className="muted">Sem permissão para consultar contas bancárias.</p>
        <p>
          <Link to="/settings">← Configurações</Link>
        </p>
      </>
    );
  }

  return (
    <section>
      <h2 style={{ marginTop: 0 }}>Contas bancárias</h2>
      <p className="muted">Cadastre e gerencie as contas usadas para abertura de caixa.</p>
      <div className="form-row" style={{ marginTop: "0.75rem" }}>
        {canManage ? (
          <button type="button" className="btn primary btn-pill" onClick={startCreate}>
            Adicionar conta bancária
          </button>
        ) : null}
      </div>

      {loading ? <p className="muted">A carregar contas…</p> : null}
      {error ? <p className="error">{error}</p> : null}

      {showForm ? (
        <form className="finance-form" onSubmit={(ev) => void onSubmit(ev)}>
          <h3 style={{ marginTop: 0 }}>{editing ? "Editar conta" : "Nova conta"}</h3>
          {saveError ? <p className="error">{saveError}</p> : null}
          <div className="form-row">
            <label>
              Banco (catálogo)
              <select
                value={form.bank_code}
                onChange={(e) => {
                  const code = e.target.value;
                  const preset = catalogByCode.get(code);
                  setForm((prev) => ({
                    ...prev,
                    bank_code: code,
                    bank_name: preset?.bank_name ?? prev.bank_name,
                    account_type: preset?.account_type_default ?? prev.account_type,
                  }));
                }}
              >
                <option value="">— Escolher —</option>
                {catalog.map((c) => (
                  <option key={`${c.bank_code ?? "no-code"}-${c.bank_name}`} value={c.bank_code ?? ""}>
                    {c.bank_code ? `${c.bank_code} - ${c.bank_name}` : c.bank_name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Nome do banco
              <input
                value={form.bank_name}
                onChange={(e) => setForm((prev) => ({ ...prev, bank_name: e.target.value }))}
                required
              />
            </label>
            <label>
              Tipo de conta
              <select
                value={form.account_type}
                onChange={(e) => setForm((prev) => ({ ...prev, account_type: e.target.value }))}
              >
                {ACCOUNT_TYPES.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="form-row" style={{ marginTop: "0.75rem" }}>
            <label>
              Agência
              <input
                value={form.branch}
                onChange={(e) => setForm((prev) => ({ ...prev, branch: e.target.value }))}
              />
            </label>
            <label>
              Conta
              <input
                value={form.account_number}
                onChange={(e) => setForm((prev) => ({ ...prev, account_number: e.target.value }))}
              />
            </label>
            <label>
              Apelido
              <input
                value={form.nickname}
                onChange={(e) => setForm((prev) => ({ ...prev, nickname: e.target.value }))}
                placeholder="Ex.: Conta Principal BB"
                required
              />
            </label>
          </div>
          <div className="form-row" style={{ marginTop: "0.75rem" }}>
            <button type="submit" className="btn primary btn-pill" disabled={saving}>
              {saving ? "A guardar…" : editing ? "Guardar alterações" : "Criar conta"}
            </button>
            <button
              type="button"
              className="btn btn-pill"
              onClick={() => {
                setShowForm(false);
                setEditing(null);
                setSaveError(null);
              }}
            >
              Cancelar
            </button>
          </div>
        </form>
      ) : null}

      {rows && rows.length > 0 ? (
        <div className="data-table-wrap" style={{ marginTop: "1rem" }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Banco</th>
                <th>Apelido</th>
                <th>Agência/Conta</th>
                <th>Tipo</th>
                <th>Status</th>
                <th>Ações</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td>{row.bank_code ? `${row.bank_code} - ${row.bank_name}` : row.bank_name}</td>
                  <td>{row.nickname}</td>
                  <td>
                    {row.branch ?? "—"} / {row.account_number ?? "—"}
                  </td>
                  <td>{row.account_type}</td>
                  <td>{row.is_active ? "Ativa" : "Desativada"}</td>
                  <td>
                    {canManage ? (
                      <>
                        <button type="button" className="btn btn-pill" onClick={() => startEdit(row)}>
                          Editar
                        </button>{" "}
                        {row.is_active ? (
                          <button type="button" className="btn btn-pill" onClick={() => void onDeactivate(row)}>
                            Desativar
                          </button>
                        ) : null}
                      </>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : rows && !loading ? (
        <p className="muted" style={{ marginTop: "1rem" }}>
          Nenhuma conta cadastrada.
        </p>
      ) : null}
    </section>
  );
}
