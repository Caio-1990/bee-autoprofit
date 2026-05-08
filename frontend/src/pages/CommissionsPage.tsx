import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import { currentMonthInputValue, formatBRL, monthRangeISO } from "../lib/format";
import type { CommissionEntryOut, CommissionSummaryOut } from "../types/commission";

export function CommissionsPage() {
  const { token } = useAuth();
  const { me } = useAuthMe();
  const canManage = me?.capabilities?.includes("commissions.manage") === true;
  const [summary, setSummary] = useState<CommissionSummaryOut | null>(null);
  const [rows, setRows] = useState<CommissionEntryOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [month, setMonth] = useState(currentMonthInputValue());
  const [statusFilter, setStatusFilter] = useState<"" | "pending" | "paid" | "cancelled">("");

  const load = useCallback(async () => {
    if (!token) {
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const sq = new URLSearchParams();
      sq.set("month", month);
      const sum = await apiJson<CommissionSummaryOut>(`/commissions/summary?${sq}`, { token });
      setSummary(sum);

      const lq = new URLSearchParams();
      if (statusFilter) {
        lq.set("payment_status", statusFilter);
      }
      const { from, to } = monthRangeISO(month);
      lq.set("date_from", from);
      lq.set("date_to", to);
      const list = await apiJson<CommissionEntryOut[]>(`/commissions?${lq}`, { token });
      setRows(list);
    } catch (e) {
      setSummary(null);
      setRows([]);
      setError(e instanceof ApiError ? e.message : "Erro ao carregar comissões.");
    } finally {
      setLoading(false);
    }
  }, [token, month, statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  async function markPaid(id: string) {
    if (!token || !canManage) {
      return;
    }
    if (!window.confirm("Marcar esta comissão como paga?")) {
      return;
    }
    try {
      await apiJson<CommissionEntryOut>(`/commissions/${id}/mark-as-paid`, {
        method: "PATCH",
        token,
      });
      await load();
    } catch (e) {
      window.alert(e instanceof ApiError ? e.message : "Erro ao atualizar.");
    }
  }

  return (
    <div className="page">
      <h1>Comissões</h1>
      <p className="muted" style={{ marginTop: "0.25rem" }}>
        Comissões por vendedor calculadas no fecho da venda.{" "}
        {canManage ? "Pode marcar pagamentos." : "Vê apenas as suas comissões."}
      </p>
      {error ? <p className="error">{error}</p> : null}

      <div className="toolbar" style={{ marginBottom: "1rem", flexWrap: "wrap", gap: "0.75rem" }}>
        <label>
          Mês (resumo)
          <input
            type="month"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            className={month ? "" : undefined}
          />
        </label>
        <label>
          Estado
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as typeof statusFilter)}
          >
            <option value="">Todos</option>
            <option value="pending">Pendente</option>
            <option value="paid">Pago</option>
            <option value="cancelled">Cancelado</option>
          </select>
        </label>
        <button type="button" className="btn btn-pill" onClick={() => void load()}>
          Atualizar
        </button>
      </div>

      {summary && !loading ? (
        <div className="kpi-grid" style={{ marginBottom: "1.25rem" }}>
          <div className="kpi-card">
            <p className="kpi-label">Pendente ({summary.count_pending})</p>
            <p className="kpi-value">{formatBRL(summary.total_pending)}</p>
          </div>
          <div className="kpi-card">
            <p className="kpi-label">Pago no mês ({summary.count_paid})</p>
            <p className="kpi-value">{formatBRL(summary.total_paid)}</p>
          </div>
          <div className="kpi-card">
            <p className="kpi-label">Cancelado (mês)</p>
            <p className="kpi-value">{formatBRL(summary.total_cancelled)}</p>
          </div>
        </div>
      ) : null}

      {loading ? <p className="muted">A carregar…</p> : null}
      {!loading && rows && rows.length === 0 ? <p className="muted">Nenhuma comissão encontrada.</p> : null}
      {!loading && rows && rows.length > 0 ? (
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Vendedor</th>
                <th>Competência</th>
                <th>Valor venda</th>
                <th>Tipo</th>
                <th>Comissão</th>
                <th>Estado</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>
                    <Link to={`/employees/${r.salesperson_id}`}>{r.salesperson_name}</Link>
                  </td>
                  <td>{r.sale_competence_date}</td>
                  <td>{formatBRL(r.sale_amount)}</td>
                  <td>{r.commission_type}</td>
                  <td>{formatBRL(r.commission_amount)}</td>
                  <td>
                    <span
                      className={`state-pill ${
                        r.payment_status === "paid"
                          ? "state-pill--disponivel"
                          : r.payment_status === "cancelled"
                            ? "state-pill--cancelado"
                            : ""
                      }`}
                    >
                      {r.payment_status === "pending"
                        ? "Pendente"
                        : r.payment_status === "paid"
                          ? "Pago"
                          : "Cancelado"}
                    </span>
                  </td>
                  <td>
                    {canManage && r.payment_status === "pending" ? (
                      <button
                        type="button"
                        className="btn primary btn-sm btn-pill"
                        onClick={() => void markPaid(r.id)}
                      >
                        Marcar pago
                      </button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
