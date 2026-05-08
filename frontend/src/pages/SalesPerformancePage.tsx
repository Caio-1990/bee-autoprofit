import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { currentMonthInputValue, formatBRL, monthRangeISO } from "../lib/format";
import type { SalespersonPerformanceOut } from "../types/commission";

function progressColor(pct: number | null | undefined): string {
  if (pct == null || Number.isNaN(pct)) {
    return "var(--muted)";
  }
  if (pct >= 90) {
    return "var(--success)";
  }
  if (pct >= 70) {
    return "#ca8a04";
  }
  return "var(--danger)";
}

export function SalesPerformancePage() {
  const { token } = useAuth();
  const [month, setMonth] = useState(currentMonthInputValue());
  const [rows, setRows] = useState<SalespersonPerformanceOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!token) {
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const q = new URLSearchParams({ month });
      const list = await apiJson<SalespersonPerformanceOut[]>(`/reports/sales-performance?${q}`, {
        token,
      });
      setRows(list);
    } catch (e) {
      setRows([]);
      setError(e instanceof ApiError ? e.message : "Erro ao carregar performance.");
    } finally {
      setLoading(false);
    }
  }, [token, month]);

  useEffect(() => {
    void load();
  }, [load]);

  const range = monthRangeISO(month);

  return (
    <div className="page">
      <h1>Performance de vendas</h1>
      <p className="muted" style={{ marginTop: "0.25rem" }}>
        Metas e comissões por vendedor no mês civil ({range.year}-{String(range.month).padStart(2, "0")}).
      </p>

      <div className="toolbar" style={{ marginBottom: "1rem" }}>
        <label>
          Mês
          <input type="month" value={month} onChange={(e) => setMonth(e.target.value)} />
        </label>
        <button type="button" className="btn btn-pill" onClick={() => void load()}>
          Atualizar
        </button>
      </div>

      {error ? <p className="error">{error}</p> : null}
      {loading ? <p className="muted">A carregar…</p> : null}
      {!loading && rows && rows.length === 0 ? (
        <p className="muted">Sem vendedores activos ou sem dados neste mês.</p>
      ) : null}

      {!loading && rows && rows.length > 0 ? (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))",
            gap: "1rem",
          }}
        >
          {rows.map((r) => {
            const pct = r.target_percentage;
            const barPct = pct != null ? Math.min(100, Math.max(0, pct)) : 0;
            const color = progressColor(pct ?? null);
            return (
              <article
                key={r.employee_id}
                className="kpi-card"
                style={{ textAlign: "left", alignItems: "stretch" }}
              >
                <h2 style={{ margin: "0 0 0.5rem", fontSize: "1.05rem" }}>
                  <Link to={`/employees/${r.employee_id}`}>{r.employee_name}</Link>
                </h2>
                <p className="muted" style={{ margin: "0 0 0.75rem", fontSize: "0.85rem" }}>
                  Meta:{" "}
                  {r.monthly_target != null && r.monthly_target !== "" ? formatBRL(r.monthly_target) : "—"} ·
                  Vendido: {formatBRL(r.total_sales)} · {r.sales_count} venda(s)
                </p>
                <div
                  style={{
                    height: "10px",
                    borderRadius: "6px",
                    background: "var(--border)",
                    overflow: "hidden",
                    marginBottom: "0.35rem",
                  }}
                >
                  <div
                    style={{
                      width: `${barPct}%`,
                      height: "100%",
                      background: color,
                      transition: "width 0.2s ease",
                    }}
                  />
                </div>
                <p style={{ margin: "0 0 0.75rem", fontWeight: 600, color }}>
                  {pct != null ? `${pct.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}% da meta` : "—"}
                </p>
                <p className="muted" style={{ margin: 0, fontSize: "0.88rem" }}>
                  Comissões: {formatBRL(r.total_commissions)}
                  <br />
                  Pagas: {formatBRL(r.commissions_paid)} · Pendentes: {formatBRL(r.commissions_pending)}
                </p>
              </article>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
