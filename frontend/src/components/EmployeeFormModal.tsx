import { useEffect, useState } from "react";
import { apiJson, ApiError } from "../api/client";
import { digitsOnlyCpf, formatCpfDigits11 } from "../lib/format";
import type { CommissionType, EmployeeOut, EmployeeType } from "../types/employee";
import type { AuthMe } from "../types/authMe";

const TYPES: { value: EmployeeType; label: string }[] = [
  { value: "vendedor", label: "Vendedor" },
  { value: "mecanico", label: "Mecânico" },
  { value: "gerente", label: "Gerente" },
  { value: "assistente", label: "Assistente" },
  { value: "outro", label: "Outro" },
];

type UserRow = { id: string; email: string };

type Props = {
  open: boolean;
  onClose: () => void;
  token: string;
  me: AuthMe | null | undefined;
  employeeId: string | null;
  onSaved: () => void;
};

export function EmployeeFormModal({ open, onClose, token, me, employeeId, onSaved }: Props) {
  const canUsersRead = me?.capabilities?.includes("users.read") === true;
  const [users, setUsers] = useState<UserRow[] | null>(null);
  const [fullName, setFullName] = useState("");
  const [cpfDigits, setCpfDigits] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [employeeType, setEmployeeType] = useState<EmployeeType>("vendedor");
  const [hireDate, setHireDate] = useState("");
  const [notes, setNotes] = useState("");
  const [userId, setUserId] = useState("");
  const [commType, setCommType] = useState<CommissionType>("percentage");
  const [commRate, setCommRate] = useState("");
  const [commFixed, setCommFixed] = useState("");
  const [monthlyTarget, setMonthlyTarget] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(false);

  useEffect(() => {
    if (!open || !canUsersRead) {
      return;
    }
    let c = false;
    (async () => {
      try {
        const list = await apiJson<UserRow[]>("/users", { token });
        if (!c) {
          setUsers(list.map((u) => ({ id: u.id, email: u.email })));
        }
      } catch {
        if (!c) {
          setUsers([]);
        }
      }
    })();
    return () => {
      c = true;
    };
  }, [open, token, canUsersRead]);

  useEffect(() => {
    if (!open) {
      return;
    }
    setErr(null);
    if (!employeeId) {
      setFullName("");
      setCpfDigits("");
      setEmail("");
      setPhone("");
      setEmployeeType("vendedor");
      setHireDate("");
      setNotes("");
      setUserId("");
      setCommType("percentage");
      setCommRate("");
      setCommFixed("");
      setMonthlyTarget("");
      return;
    }
    let c = false;
    setInitializing(true);
    (async () => {
      try {
        const e = await apiJson<EmployeeOut>(`/employees/${employeeId}`, { token });
        if (c) {
          return;
        }
        setFullName(e.full_name);
        setCpfDigits(digitsOnlyCpf(e.cpf));
        setEmail(e.email ?? "");
        setPhone(e.phone ?? "");
        setEmployeeType(e.employee_type);
        setHireDate(e.hire_date ?? "");
        setNotes(e.notes ?? "");
        setUserId(e.user_id ?? "");
        const cfg = e.salesperson_config;
        if (cfg) {
          setCommType(cfg.commission_type);
          setCommRate(cfg.commission_rate != null ? String(cfg.commission_rate) : "");
          setCommFixed(cfg.commission_fixed_value != null ? String(cfg.commission_fixed_value) : "");
          setMonthlyTarget(cfg.monthly_sales_target != null ? String(cfg.monthly_sales_target) : "");
        } else {
          setCommType("percentage");
          setCommRate("");
          setCommFixed("");
          setMonthlyTarget("");
        }
      } catch (e) {
        if (!c) {
          setErr(e instanceof ApiError ? e.message : "Erro ao carregar funcionário.");
        }
      } finally {
        if (!c) {
          setInitializing(false);
        }
      }
    })();
    return () => {
      c = true;
    };
  }, [open, employeeId, token]);

  async function submit() {
    setErr(null);
    if (!fullName.trim()) {
      setErr("Nome é obrigatório.");
      return;
    }
    const cpf = digitsOnlyCpf(cpfDigits);
    if (cpf.length !== 11) {
      setErr("CPF deve ter 11 dígitos.");
      return;
    }
    setLoading(true);
    try {
      const body: Record<string, unknown> = {
        full_name: fullName.trim(),
        employee_type: employeeType,
        notes: notes.trim() || null,
        hire_date: hireDate.trim() || null,
        email: email.trim() || null,
        phone: phone.trim() || null,
        user_id: userId.trim() || null,
      };
      if (!employeeId) {
        body.cpf = cpf;
      }
      let id = employeeId;
      if (employeeId) {
        await apiJson<EmployeeOut>(`/employees/${employeeId}`, {
          method: "PATCH",
          token,
          body: JSON.stringify(body),
        });
      } else {
        const created = await apiJson<EmployeeOut>("/employees", {
          method: "POST",
          token,
          body: JSON.stringify(body),
        });
        id = created.id;
      }
      const pct = commRate.trim().replace(",", ".");
      const fix = commFixed.trim().replace(/\s/g, "").replace(",", ".");
      const meta = monthlyTarget.trim().replace(/\s/g, "").replace(",", ".");
      const hasComm =
        (commType === "percentage" && pct !== "") ||
        (commType === "fixed_value" && fix !== "") ||
        (commType === "hybrid" && pct !== "" && fix !== "");
      if (employeeType === "vendedor" && id) {
        if (meta !== "" && !hasComm) {
          setErr("Para definir meta mensal, preencha também as regras de comissão.");
          setLoading(false);
          return;
        }
        if (hasComm) {
          const cfgBody: Record<string, unknown> = {
            commission_type: commType,
            commission_rate: commType === "fixed_value" ? null : pct !== "" ? pct : null,
            commission_fixed_value: commType === "percentage" ? null : fix !== "" ? fix : null,
            monthly_sales_target: meta !== "" ? meta : null,
          };
          if (commType === "percentage" && !pct) {
            setErr("Indique a taxa de comissão (%).");
            setLoading(false);
            return;
          }
          if (commType === "fixed_value" && !fix) {
            setErr("Indique o valor por venda (R$).");
            setLoading(false);
            return;
          }
          if (commType === "hybrid" && (!pct || !fix)) {
            setErr("No modo híbrido, preencha taxa (%) e valor por venda (R$).");
            setLoading(false);
            return;
          }
          await apiJson(`/employees/${id}/salesperson-config`, {
            method: "POST",
            token,
            body: JSON.stringify(cfgBody),
          });
        }
      }
      onSaved();
      onClose();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Erro ao guardar.");
    } finally {
      setLoading(false);
    }
  }

  if (!open) {
    return null;
  }

  return (
    <div className="modal-overlay" role="presentation" onClick={onClose}>
      <div
        className="modal-panel modal-panel--employee-form"
        role="dialog"
        aria-modal="true"
        aria-labelledby="employee-form-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="employee-form-title" className="section-title" style={{ marginTop: 0 }}>
          {employeeId ? "Editar funcionário" : "Novo funcionário"}
        </h2>
        {initializing ? <p className="muted">A carregar…</p> : null}
        {err ? <p className="error">{err}</p> : null}
        <div className="form-row" style={{ flexDirection: "column", gap: "0.65rem" }}>
          <label>
            Nome completo *
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} />
          </label>
          <label>
            CPF *
            <input
              value={formatCpfDigits11(cpfDigits)}
              onChange={(e) => setCpfDigits(digitsOnlyCpf(e.target.value))}
              placeholder="000.000.000-00"
              inputMode="numeric"
              disabled={!!employeeId}
            />
          </label>
          {employeeId ? (
            <p className="muted" style={{ fontSize: "0.8rem", margin: 0 }}>
              O CPF não pode ser alterado após criação.
            </p>
          ) : null}
          <label>
            E-mail
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          <label>
            Telefone
            <input value={phone} onChange={(e) => setPhone(e.target.value)} />
          </label>
          <label>
            Tipo *
            <select value={employeeType} onChange={(e) => setEmployeeType(e.target.value as EmployeeType)}>
              {TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Data de contratação
            <input type="date" value={hireDate} onChange={(e) => setHireDate(e.target.value)} />
          </label>
          {canUsersRead ? (
            <label>
              Vincular a utilizador (opcional)
              <select value={userId} onChange={(e) => setUserId(e.target.value)}>
                <option value="">— Nenhum —</option>
                {(users ?? []).map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.email}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
          <label>
            Observações
            <textarea value={notes} onChange={(e) => setNotes(e.target.value)} rows={3} />
          </label>
        </div>

        {employeeType === "vendedor" ? (
          <section className="employee-commission-section" aria-labelledby="commission-section-title">
            <h3 id="commission-section-title" className="employee-commission-section__title">
              Configuração de Comissões (Vendedor)
            </h3>
            <p className="employee-commission-section__hint muted">
              Opcional. Escolha o tipo e preencha os campos pedidos; a{" "}
              <strong>meta mensal</strong> pode ficar vazia ou acompanhar qualquer tipo.
            </p>
            <span id="commission-type-label" className="employee-commission-section__subtype-label">
              Tipo de comissão
            </span>
            <div
              className="commission-type-radios"
              role="radiogroup"
              aria-labelledby="commission-type-label"
            >
              <label>
                <input
                  type="radio"
                  name="employee-commission-type"
                  checked={commType === "percentage"}
                  onChange={() => setCommType("percentage")}
                />
                <span>Percentual</span>
              </label>
              <label>
                <input
                  type="radio"
                  name="employee-commission-type"
                  checked={commType === "fixed_value"}
                  onChange={() => setCommType("fixed_value")}
                />
                <span>Valor fixo</span>
              </label>
              <label>
                <input
                  type="radio"
                  name="employee-commission-type"
                  checked={commType === "hybrid"}
                  onChange={() => setCommType("hybrid")}
                />
                <span>Híbrido</span>
              </label>
            </div>
            <div className="employee-commission-fields">
              {commType === "percentage" || commType === "hybrid" ? (
                <label>
                  Taxa de comissão (%)
                  <input
                    value={commRate}
                    onChange={(e) => setCommRate(e.target.value)}
                    placeholder="ex: 5.5"
                    inputMode="decimal"
                    autoComplete="off"
                  />
                </label>
              ) : null}
              {commType === "fixed_value" || commType === "hybrid" ? (
                <label>
                  Valor por venda (R$)
                  <input
                    value={commFixed}
                    onChange={(e) => setCommFixed(e.target.value)}
                    placeholder="ex: 500.00"
                    inputMode="decimal"
                    autoComplete="off"
                  />
                </label>
              ) : null}
              <label>
                Meta mensal de vendas (R$) — opcional
                <input
                  value={monthlyTarget}
                  onChange={(e) => setMonthlyTarget(e.target.value)}
                  placeholder="ex: 100000.00"
                  inputMode="decimal"
                  autoComplete="off"
                />
              </label>
            </div>
          </section>
        ) : null}

        <div style={{ marginTop: "1rem", display: "flex", gap: "0.5rem", justifyContent: "flex-end" }}>
          <button type="button" className="btn btn-pill" onClick={onClose}>
            Cancelar
          </button>
          <button
            type="button"
            className="btn primary btn-pill"
            disabled={loading || initializing}
            onClick={() => void submit()}
          >
            {loading ? "A guardar…" : "Guardar"}
          </button>
        </div>
      </div>
    </div>
  );
}
