import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { EmployeeFormModal } from "../components/EmployeeFormModal";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import { currentMonthInputValue, formatBRL } from "../lib/format";
import type { CommissionEntryOut, SalespersonPerformanceOut } from "../types/commission";
import type { EmployeeOut } from "../types/employee";

export function EmployeeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { token } = useAuth();
  const { me } = useAuthMe();
  const canManage = me?.capabilities?.includes("employees.manage") === true;
  const canCommissions = me?.capabilities?.includes("commissions.view") === true;
  const [emp, setEmp] = useState<EmployeeOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [editOpen, setEditOpen] = useState(false);
  const [perf, setPerf] = useState<SalespersonPerformanceOut | null>(null);
  const [perfErr, setPerfErr] = useState<string | null>(null);
  const [recentCommissions, setRecentCommissions] = useState<CommissionEntryOut[]>([]);

  const load = useCallback(async () => {
    if (!token || !id) {
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const e = await apiJson<EmployeeOut>(`/employees/${id}`, { token });
      setEmp(e);
    } catch (e) {
      setEmp(null);
      setError(e instanceof ApiError ? e.message : "Funcionário não encontrado.");
    } finally {
      setLoading(false);
    }
  }, [token, id]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!token || !id || !emp || emp.employee_type !== "vendedor" || !canCommissions) {
      setPerf(null);
      setPerfErr(null);
      setRecentCommissions([]);
      return;
    }
    let c = false;
    (async () => {
      setPerfErr(null);
      try {
        const p = await apiJson<SalespersonPerformanceOut>(
          `/employees/${id}/performance?month=${currentMonthInputValue()}`,
          { token },
        );
        if (!c) {
          setPerf(p);
        }
      } catch (e) {
        if (!c) {
          setPerf(null);
          setPerfErr(e instanceof ApiError ? e.message : "Sem dados de performance.");
        }
      }
      try {
        const list = await apiJson<CommissionEntryOut[]>(`/commissions?salesperson_id=${id}`, { token });
        if (!c) {
          setRecentCommissions(list.slice(0, 10));
        }
      } catch {
        if (!c) {
          setRecentCommissions([]);
        }
      }
    })();
    return () => {
      c = true;
    };
  }, [token, id, emp, canCommissions]);

  async function deactivate() {
    if (!token || !id || !canManage) {
      return;
    }
    if (!window.confirm("Desativar este funcionário?")) {
      return;
    }
    try {
      await apiJson<EmployeeOut>(`/employees/${id}`, { method: "DELETE", token });
      await load();
    } catch (e) {
      window.alert(e instanceof ApiError ? e.message : "Erro.");
    }
  }

  async function reactivate() {
    if (!token || !id || !canManage) {
      return;
    }
    try {
      await apiJson<EmployeeOut>(`/employees/${id}`, {
        method: "PATCH",
        token,
        body: JSON.stringify({ is_active: true }),
      });
      await load();
    } catch (e) {
      window.alert(e instanceof ApiError ? e.message : "Erro.");
    }
  }

  if (!id) {
    return <p className="error">ID inválido.</p>;
  }

  return (
    <div className="page">
      <p>
        <Link to="/employees">← Funcionários</Link>
      </p>
      {loading ? <p className="muted">A carregar…</p> : null}
      {error ? <p className="error">{error}</p> : null}
      {emp && !loading ? (
        <>
          <header className="vehicle-detail-header">
            <h1>{emp.full_name}</h1>
            <span className={`state-pill ${emp.is_active ? "state-pill--disponivel" : "state-pill--cancelado"}`}>
              {emp.is_active ? "Ativo" : "Inativo"}
            </span>
          </header>

          <section className="detail-section">
            <h2 className="section-title">Dados pessoais</h2>
            <div className="kpi-grid">
              <div className="kpi-card">
                <p className="kpi-label">CPF</p>
                <p className="kpi-value" style={{ fontSize: "1rem" }}>
                  {emp.cpf}
                </p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Tipo</p>
                <p className="kpi-value" style={{ fontSize: "1rem" }}>
                  {emp.employee_type}
                </p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">E-mail</p>
                <p className="kpi-value" style={{ fontSize: "1rem" }}>
                  {emp.email ?? "—"}
                </p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Telefone</p>
                <p className="kpi-value" style={{ fontSize: "1rem" }}>
                  {emp.phone ?? "—"}
                </p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Utilizador vinculado</p>
                <p className="kpi-value" style={{ fontSize: "0.95rem" }}>
                  {emp.user_email ?? "—"}
                </p>
              </div>
            </div>
            {emp.notes ? (
              <p className="muted" style={{ marginTop: "0.75rem" }}>
                <strong>Notas:</strong> {emp.notes}
              </p>
            ) : null}
          </section>

          {emp.employee_type === "vendedor" && emp.salesperson_config ? (
            <section className="detail-section">
              <h2 className="section-title">Comissão e meta</h2>
              <p className="muted">
                Tipo: <strong>{emp.salesperson_config.commission_type}</strong>
                {emp.salesperson_config.commission_rate != null ? (
                  <>
                    {" "}
                    · Taxa: <strong>{emp.salesperson_config.commission_rate}%</strong>
                  </>
                ) : null}
                {emp.salesperson_config.commission_fixed_value != null ? (
                  <>
                    {" "}
                    · Fixo: <strong>{formatBRL(emp.salesperson_config.commission_fixed_value)}</strong>
                  </>
                ) : null}
                {emp.salesperson_config.monthly_sales_target != null ? (
                  <>
                    {" "}
                    · Meta mensal: <strong>{formatBRL(emp.salesperson_config.monthly_sales_target)}</strong>
                  </>
                ) : null}
              </p>
            </section>
          ) : null}

          {emp.employee_type === "vendedor" && canCommissions ? (
            <section className="detail-section">
              <h2 className="section-title">Performance (mês actual)</h2>
              {perfErr ? <p className="error">{perfErr}</p> : null}
              {perf ? (
                <div className="kpi-grid">
                  <div className="kpi-card">
                    <p className="kpi-label">Vendido no mês</p>
                    <p className="kpi-value">{formatBRL(perf.total_sales)}</p>
                    <p className="muted" style={{ margin: "0.35rem 0 0", fontSize: "0.8rem" }}>
                      {perf.sales_count} venda(s)
                    </p>
                  </div>
                  <div className="kpi-card">
                    <p className="kpi-label">Meta mensal</p>
                    <p className="kpi-value">
                      {perf.monthly_target != null && perf.monthly_target !== ""
                        ? formatBRL(perf.monthly_target)
                        : "—"}
                    </p>
                    {perf.target_percentage != null ? (
                      <p className="muted" style={{ margin: "0.35rem 0 0", fontSize: "0.8rem" }}>
                        {perf.target_percentage.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}% da meta
                      </p>
                    ) : null}
                  </div>
                  <div className="kpi-card">
                    <p className="kpi-label">Comissões no mês</p>
                    <p className="kpi-value">{formatBRL(perf.total_commissions)}</p>
                    <p className="muted" style={{ margin: "0.35rem 0 0", fontSize: "0.8rem" }}>
                      Pagas {formatBRL(perf.commissions_paid)} · Pendentes{" "}
                      {formatBRL(perf.commissions_pending)}
                    </p>
                  </div>
                </div>
              ) : !perfErr ? (
                <p className="muted">A carregar indicadores…</p>
              ) : null}
            </section>
          ) : null}

          {emp.employee_type === "vendedor" && canCommissions ? (
            <section className="detail-section">
              <h2 className="section-title">Últimas comissões (todas)</h2>
              {recentCommissions.length === 0 ? (
                <p className="muted">Nenhum registo de comissão ainda.</p>
              ) : (
                <ul className="list" style={{ gap: "0.35rem" }}>
                  {recentCommissions.map((c) => (
                    <li key={c.id} style={{ padding: "0.75rem 1rem" }}>
                      <strong>{c.sale_competence_date}</strong> · Venda {formatBRL(c.sale_amount)} · Comissão{" "}
                      {formatBRL(c.commission_amount)}{" "}
                      <span className="muted">
                        ({c.payment_status === "pending" ? "pendente" : c.payment_status === "paid" ? "pago" : "cancelado"})
                      </span>
                    </li>
                  ))}
                </ul>
              )}
              <p style={{ marginTop: "0.75rem" }}>
                <Link to="/commissions" className="btn btn-sm btn-pill">
                  Ver comissões
                </Link>
              </p>
            </section>
          ) : null}

          {emp.employee_type === "mecanico" ? (
            <section className="detail-section">
              <h2 className="section-title">Serviços executados</h2>
              <p className="muted">Em evolução: registo de serviços por mecânico.</p>
            </section>
          ) : null}

          {canManage ? (
            <div className="vehicle-core-actions" style={{ marginTop: "1rem" }}>
              <button type="button" className="btn primary btn-pill" onClick={() => setEditOpen(true)}>
                Editar
              </button>
              {emp.is_active ? (
                <button type="button" className="btn btn-pill btn-danger-outline" onClick={() => void deactivate()}>
                  Desativar
                </button>
              ) : (
                <button type="button" className="btn btn-pill" onClick={() => void reactivate()}>
                  Reativar
                </button>
              )}
              <button type="button" className="btn btn-pill" onClick={() => navigate("/employees")}>
                Voltar à lista
              </button>
            </div>
          ) : null}

          {token && canManage ? (
            <EmployeeFormModal
              open={editOpen}
              onClose={() => setEditOpen(false)}
              token={token}
              me={me}
              employeeId={id}
              onSaved={() => void load()}
            />
          ) : null}
        </>
      ) : null}
    </div>
  );
}
