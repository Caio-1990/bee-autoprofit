import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { InventoryValueModal } from "../components/InventoryValueModal";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useInventoryValue } from "../hooks/useInventoryValue";
import { VEHICLE_STATE_LABEL } from "../domain/vehicleState";
import {
  currentMonthInputValue,
  formatBRL,
  formatDurationSeconds,
  monthRangeISO,
} from "../lib/format";
import type {
  DashboardOverview,
  ProfitabilitySort,
  VehicleProfitabilityList,
} from "../types/dashboard";
import type { VehicleOut } from "../types/vehicles";

const VEHICLE_STATE_ORDER = ["rascunho", "em_preparacao", "disponivel", "vendido", "cancelado"] as const;

function toNumber(value: string | number | null | undefined): number {
  if (value == null || value === "") {
    return 0;
  }
  const n = typeof value === "string" ? Number(value) : value;
  return Number.isNaN(n) ? 0 : n;
}

function pct(current: number, goal: number): number {
  if (goal <= 0) {
    return 0;
  }
  return Math.max(0, Math.min(100, (current / goal) * 100));
}

function GaugeCard(props: {
  title: string;
  current: number;
  goal: number;
  colorClass: "gauge-revenue" | "gauge-profit";
  help: string;
}) {
  const progress = pct(props.current, props.goal);
  const angle = -120 + (progress / 100) * 240;
  return (
    <article className="gauge-card" title={props.help}>
      <div className="gauge-card-head">
        <p className="kpi-label">{props.title}</p>
        <span className="gauge-pill">{progress.toFixed(0)}%</span>
      </div>
      <svg viewBox="0 0 220 130" className={`goal-gauge ${props.colorClass}`} aria-hidden="true">
        <path d="M20 110 A90 90 0 0 1 200 110" className="gauge-track" />
        <path
          d="M20 110 A90 90 0 0 1 200 110"
          className="gauge-progress"
          style={{ strokeDasharray: `${(progress / 100) * 282.74} 282.74` }}
        />
        <g transform={`translate(110 110) rotate(${angle})`}>
          <line x1="0" y1="0" x2="0" y2="-74" className="gauge-needle" />
        </g>
        <circle cx="110" cy="110" r="6" className="gauge-core" />
      </svg>
      <div className="gauge-values">
        <span>{formatBRL(props.current)}</span>
        <span>{props.goal > 0 ? `Meta: ${formatBRL(props.goal)}` : "Defina a meta em Configurações"}</span>
      </div>
    </article>
  );
}

export function DashboardPage() {
  const { token } = useAuth();
  const [mode, setMode] = useState<"caixa" | "competencia">("competencia");
  const [period, setPeriod] = useState(currentMonthInputValue);
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [vehiclesByState, setVehiclesByState] = useState<Record<string, number> | null>(null);
  const [prof, setProf] = useState<VehicleProfitabilityList | null>(null);
  const [profSort, setProfSort] = useState<ProfitabilitySort>("profit_desc");
  const [profError, setProfError] = useState<string | null>(null);
  const [profLoading, setProfLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const inventory = useInventoryValue(token);
  const [inventoryModalOpen, setInventoryModalOpen] = useState(false);

  useEffect(() => {
    if (!token) {
      return;
    }
    const { from, to, year, month } = monthRangeISO(period);
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const q = new URLSearchParams({
          mode,
          date_from: from,
          date_to: to,
          sales_year: String(year),
          sales_month: String(month),
        });
        const res = await apiJson<DashboardOverview>(`/dashboard/overview?${q}`, { token });
        if (!cancelled) {
          setData(res);
        }
        try {
          const vlist = await apiJson<VehicleOut[]>("/vehicles", { token });
          if (!cancelled) {
            const m: Record<string, number> = {};
            for (const v of vlist) {
              m[v.state] = (m[v.state] ?? 0) + 1;
            }
            setVehiclesByState(m);
          }
        } catch {
          if (!cancelled) {
            setVehiclesByState(null);
          }
        }
      } catch (e) {
        if (!cancelled) {
          setData(null);
          setVehiclesByState(null);
          if (e instanceof ApiError && e.status === 403) {
            setError("Sem permissão para ver o dashboard (financeiro e veículos).");
          } else {
            setError(e instanceof ApiError ? e.message : "Não foi possível carregar o dashboard.");
          }
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [token, mode, period]);

  useEffect(() => {
    if (!token) {
      return;
    }
    const { from, to } = monthRangeISO(period);
    let cancelled = false;
    (async () => {
      setProfLoading(true);
      setProfError(null);
      try {
        const pq = new URLSearchParams({
          date_from: from,
          date_to: to,
          sort: profSort,
        });
        const res = await apiJson<VehicleProfitabilityList>(
          `/dashboard/vehicle-profitability?${pq}`,
          { token },
        );
        if (!cancelled) {
          setProf(res);
        }
      } catch (e) {
        if (!cancelled) {
          setProf(null);
          if (e instanceof ApiError && e.status === 403) {
            setProfError("Sem permissão para ver a rentabilidade (financeiro e veículos).");
          } else {
            setProfError(
              e instanceof ApiError ? e.message : "Não foi possível carregar a rentabilidade.",
            );
          }
        }
      } finally {
        if (!cancelled) {
          setProfLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [token, period, profSort]);

  const fr = data?.finance_report;
  const vk = data?.vehicle_kpis;
  const sm = data?.sales_calendar;
  const vehicleUnitsTotal = vehiclesByState
    ? Object.values(vehiclesByState).reduce((a, n) => a + n, 0)
    : 0;
  const salesRevenue = toNumber(sm?.total_sales_amount);
  const goalRevenue = toNumber(sm?.goal_monthly_revenue);
  const profitFromSales = useMemo(() => {
    if (!prof?.rows?.length) {
      return 0;
    }
    return prof.rows.reduce((sum, row) => sum + toNumber(row.gross_profit), 0);
  }, [prof]);
  const goalProfit = toNumber(sm?.goal_monthly_profit);
  const financeBars = useMemo(() => {
    if (!fr) {
      return [];
    }
    return [
      { id: "receitas", label: "Receitas", value: Math.max(0, toNumber(fr.total_receitas)) },
      { id: "despesas", label: "Despesas", value: Math.max(0, toNumber(fr.total_despesas)) },
      { id: "saldo", label: "Saldo", value: Math.max(0, Math.abs(toNumber(fr.saldo))) },
    ];
  }, [fr]);
  const financeBarMax = Math.max(...financeBars.map((b) => b.value), 1);
  const stateBars = useMemo(() => {
    if (!vehiclesByState || vehicleUnitsTotal <= 0) {
      return [];
    }
    return VEHICLE_STATE_ORDER.map((st) => {
      const count = vehiclesByState[st] ?? 0;
      return {
        id: st,
        label: VEHICLE_STATE_LABEL[st] ?? st,
        count,
        ratio: count / vehicleUnitsTotal,
      };
    }).filter((item) => item.count > 0);
  }, [vehicleUnitsTotal, vehiclesByState]);

  return (
    <div className="page">
      <h1>Dashboard</h1>
      <p className="muted dashboard-intro">
        <span>Resumo do mês e modo financeiro seleccionados.</span>
        <HelpTip label="Como estes números se combinam">
          <span>
            O bloco financeiro segue o modo (caixa ou competência) e o intervalo de datas do mês. Vendas e comissões
            usam sempre o mês civil indicado, independentemente do modo financeiro.
          </span>
        </HelpTip>
      </p>
      <div className="toolbar">
        <label>
          Mês{" "}
          <input
            type="month"
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
          />
        </label>
        <label>
          Modo financeiro{" "}
          <select value={mode} onChange={(e) => setMode(e.target.value as "caixa" | "competencia")}>
            <option value="competencia">Competência</option>
            <option value="caixa">Caixa</option>
          </select>
        </label>
      </div>

      {!loading && !error ? (
        <div className="dashboard-shortcuts" aria-label="Atalhos">
          <Link to="/vehicles" className="shortcut-card">
            <span className="shortcut-title">Veículos</span>
            <span className="shortcut-desc">Stock, estados, referência de mercado e vendas na ficha</span>
          </Link>
          <Link to="/finance" className="shortcut-card">
            <span className="shortcut-title">Financeiro</span>
            <span className="shortcut-desc">Lançamentos, resumo e despesas por veículo</span>
          </Link>
        </div>
      ) : null}

      {!inventory.forbidden && token ? (
        <section
          className="dashboard-panel dashboard-inventory-stock-card"
          style={{ marginBottom: "1.25rem" }}
          aria-label="Valor do stock"
        >
          <h2 className="section-title" style={{ marginTop: 0 }}>
            Valor do stock
          </h2>
          <p className="muted panel-note" style={{ marginTop: 0, fontSize: "0.85rem" }}>
            Soma dos preços planejados (ou custo total como estimativa) vs referências FIPE nos veículos ainda não
            vendidos (rascunho, preparação ou disponível).
          </p>
          {inventory.loading && !inventory.data ? <p className="muted">A carregar…</p> : null}
          {inventory.error ? <p className="error">{inventory.error}</p> : null}
          {inventory.data ? (
            <>
              {inventory.data.vehicles_without_planned_price > 0 ? (
                <p
                  className="muted"
                  style={{
                    margin: "0.5rem 0",
                    padding: "0.4rem 0.65rem",
                    borderRadius: "var(--radius-sm)",
                    background: "var(--warn-bg, rgba(255, 180, 0, 0.15))",
                    fontSize: "0.88rem",
                  }}
                >
                  {inventory.data.vehicles_without_planned_price} veículo(s) sem preço planejado — usando{" "}
                  <strong>custo total</strong> como estimativa nos totais.
                </p>
              ) : null}
              <p className="kpi-label" style={{ marginBottom: "0.25rem" }}>
                Valor total planejado
              </p>
              <p className="kpi-value" style={{ fontSize: "1.35rem", fontWeight: 700 }}>
                {formatBRL(inventory.data.total_planned_value)}
              </p>
              <p className="kpi-label" style={{ marginTop: "0.85rem", marginBottom: "0.25rem" }}>
                Valor FIPE (referência, soma nas fichas preenchidas)
              </p>
              <p className="kpi-value">{formatBRL(inventory.data.total_fipe_value)}</p>
              <p className="kpi-label" style={{ marginTop: "0.85rem", marginBottom: "0.25rem" }}>
                Diferença (planejado − FIPE)
              </p>
              <p
                className="kpi-value"
                style={{
                  color:
                    toNumber(inventory.data.difference) >= 0 ? "var(--success)" : "var(--danger)",
                }}
              >
                {toNumber(inventory.data.difference) >= 0 ? "+" : ""}
                {formatBRL(inventory.data.difference)}
                {inventory.data.difference_percentage != null ? (
                  <span className="muted" style={{ fontSize: "0.92rem", marginLeft: "0.35rem" }}>
                    (
                    {inventory.data.difference_percentage >= 0 ? "+" : ""}
                    {new Intl.NumberFormat("pt-BR", {
                      maximumFractionDigits: 2,
                      minimumFractionDigits: 2,
                    }).format(inventory.data.difference_percentage)}
                    %)
                  </span>
                ) : (
                  <span className="muted" style={{ fontSize: "0.85rem", marginLeft: "0.35rem" }}>
                    (sem base FIPE agregada)
                  </span>
                )}
              </p>
              <p className="muted" style={{ marginTop: "0.65rem" }}>
                {inventory.data.vehicle_count} veículo(s) no stock considerado
              </p>
              <div style={{ marginTop: "0.75rem" }}>
                <button
                  type="button"
                  className="btn primary btn-pill"
                  disabled={inventory.data.breakdown.length === 0}
                  onClick={() => setInventoryModalOpen(true)}
                >
                  Ver detalhes
                </button>
              </div>
            </>
          ) : null}
        </section>
      ) : null}

      {loading ? <p>A carregar…</p> : null}
      {error ? <p className="error">{error}</p> : null}

      {fr && !loading ? (
        <section className="dashboard-panels">
          <article className="dashboard-panel panel-finance">
            <h2 className="section-title">Financeiro ({fr.mode === "caixa" ? "caixa" : "competência"})</h2>
            <p className="muted panel-note">{fr.mode_label}</p>
            <p className="muted panel-note-sm">
              {fr.date_from} → {fr.date_to} · {fr.lançamentos_considerados} lançamentos
            </p>
            <div className="kpi-grid">
              <div className="kpi-card">
                <p className="kpi-label">Receitas</p>
                <p className="kpi-value">{formatBRL(fr.total_receitas)}</p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Despesas</p>
                <p className="kpi-value">{formatBRL(fr.total_despesas)}</p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Saldo</p>
                <p className="kpi-value">{formatBRL(fr.saldo)}</p>
              </div>
            </div>
            <div className="chart-bars" aria-label="Comparativo financeiro">
              {financeBars.map((bar) => (
                <div key={bar.id} className={`chart-bar-item ${bar.id}`}>
                  <div className="chart-bar-head">
                    <span>{bar.label}</span>
                    <strong>{formatBRL(bar.value)}</strong>
                  </div>
                  <div className="chart-bar-track">
                    <span
                      className="chart-bar-fill"
                      style={{ width: `${Math.max(5, (bar.value / financeBarMax) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </article>

          <article className="dashboard-panel panel-states">
            <h2 className="section-title">Unidades por estado</h2>
            <p className="muted panel-note">Distribuição atual da loja.</p>
            {vehicleUnitsTotal === 0 ? (
              <p className="muted">Sem veículos registados.</p>
            ) : (
              <div className="state-bars" aria-label="Distribuição de estados">
                {stateBars.map((item) => (
                  <div key={item.id} className="state-row">
                    <div className="state-row-head">
                      <span>{item.label}</span>
                      <strong>
                        {item.count} · {(item.ratio * 100).toFixed(0)}%
                      </strong>
                    </div>
                    <div className="state-row-track">
                      <span className="state-row-fill" style={{ width: `${item.ratio * 100}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </article>
        </section>
      ) : null}

      {vk && !loading ? (
        <>
          <h2 className="section-title">Veículos (operacional)</h2>
          <div className="kpi-grid">
            <div className="kpi-card">
              <p className="kpi-label">Na análise</p>
              <p className="kpi-value">{vk.vehicles_considered}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Vendidos</p>
              <p className="kpi-value">{vk.sold_count}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Cancelados</p>
              <p className="kpi-value">{vk.cancelled_count}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Em pipeline c/ stock</p>
              <p className="kpi-value">{vk.in_pipeline_with_stock}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Tempo médio stock (vendidos)</p>
              <p className="kpi-value">
                {formatDurationSeconds(vk.avg_seconds_total_operational_sold)}
              </p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Média em preparação (vendidos)</p>
              <p className="kpi-value">
                {formatDurationSeconds(vk.avg_seconds_in_preparation_sold)}
              </p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Média disponível (vendidos)</p>
              <p className="kpi-value">{formatDurationSeconds(vk.avg_seconds_disponivel_sold)}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Com ref. de mercado</p>
              <p className="kpi-value">{vk.vehicles_com_referencia_fipe}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Com código de referência</p>
              <p className="kpi-value">{vk.vehicles_com_codigo_fipe}</p>
            </div>
          </div>
        </>
      ) : null}

      {sm && !loading ? (
        <section>
          <h2 className="section-title">
            Vendas ({String(sm.calendar_month).padStart(2, "0")}/{sm.calendar_year})
          </h2>
          <div className="kpi-grid">
            <div className="kpi-card">
              <p className="kpi-label">Nº vendas</p>
              <p className="kpi-value">{sm.sales_count}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Total vendido</p>
              <p className="kpi-value">{formatBRL(sm.total_sales_amount)}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Comissões no mês</p>
              <p className="kpi-value">{formatBRL(sm.total_commission_in_month)}</p>
            </div>
          </div>
          <div className="goal-gauge-grid">
            <GaugeCard
              title="Meta de receita"
              current={salesRevenue}
              goal={goalRevenue}
              colorClass="gauge-revenue"
              help="Conta-giros de receita: progresso de vendas no mês em relação à meta."
            />
            <GaugeCard
              title="Meta de lucro"
              current={profitFromSales}
              goal={goalProfit}
              colorClass="gauge-profit"
              help="Conta-giros de lucro: soma do lucro bruto das vendas do mês em relação à meta."
            />
          </div>
        </section>
      ) : null}

      {!loading && !error ? (
        <section>
          <h2 className="section-title section-title-with-help">
            Rentabilidade (vendidos no mês do calendário)
            <HelpTip label="Como esta lista é montada">
              <span>
                Inclui vendas cuja <strong>data de competência</strong> coincide com o mês escolhido. Lucro bruto =
                valor de venda − custo do veículo (CMV). Valores de referência de mercado vêm do que está guardado na
                ficha; esta vista não volta a consultar preços automaticamente.
              </span>
            </HelpTip>
          </h2>
          <div className="toolbar" style={{ marginBottom: "0.75rem" }}>
            <label>
              Ordenar{" "}
              <select
                value={profSort}
                onChange={(e) => setProfSort(e.target.value as ProfitabilitySort)}
              >
                <option value="profit_desc">Lucro bruto (maior → menor)</option>
                <option value="profit_asc">Lucro bruto (menor → maior)</option>
                <option value="margin_desc">Margem s/ venda (maior → menor)</option>
                <option value="margin_asc">Margem s/ venda (menor → maior)</option>
                <option value="date_desc">Data de venda (mais recente)</option>
                <option value="date_asc">Data de venda (mais antiga)</option>
              </select>
            </label>
          </div>
          {profLoading ? <p className="muted">A carregar tabela de rentabilidade…</p> : null}
          {profError ? <p className="error">{profError}</p> : null}
          {prof && !profLoading && !profError && prof.rows.length === 0 ? (
            <p className="muted">Nenhuma venda com competência neste mês.</p>
          ) : null}
          {prof && !profLoading && !profError && prof.rows.length > 0 ? (
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Veículo</th>
                    <th>Data venda</th>
                    <th className="num">Venda</th>
                    <th className="num">CMV</th>
                    <th className="num">Lucro bruto</th>
                    <th className="num">Margem</th>
                    <th className="num">Ref. mercado</th>
                    <th className="num">Δ venda</th>
                    <th className="num">% / ref.</th>
                    <th>vs ref.</th>
                    <th>Tempo em stock</th>
                  </tr>
                </thead>
                <tbody>
                  {prof.rows.map((r) => {
                    const loss = Number(r.gross_profit) < 0;
                    return (
                      <tr key={r.sale_id} className={loss ? "row-loss" : undefined}>
                        <td>
                          <Link to={`/vehicles/${r.vehicle_id}`}>
                            {(r.plate || "—").trim() || "—"}{" "}
                            <span className="muted" style={{ fontWeight: 400 }}>
                              {r.brand} {r.model}
                              {r.model_year != null ? ` ${r.model_year}` : ""}
                            </span>
                          </Link>
                        </td>
                        <td>{r.sale_competence_date}</td>
                        <td className="num">{formatBRL(r.total_sale_amount)}</td>
                        <td className="num">{formatBRL(r.cmv_total)}</td>
                        <td className="num">{formatBRL(r.gross_profit)}</td>
                        <td className="num">
                          {r.margin_percent_on_sale == null
                            ? "—"
                            : `${Number(r.margin_percent_on_sale).toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%`}
                        </td>
                        <td className="num">
                          {r.reference_fipe_price == null ? (
                            "—"
                          ) : (
                            <>
                              {formatBRL(r.reference_fipe_price)}
                              {r.fipe_reference_month ? (
                                <span
                                  className="muted"
                                  style={{ display: "block", fontSize: "0.78rem", fontWeight: 400 }}
                                >
                                  {r.fipe_reference_month}
                                </span>
                              ) : null}
                            </>
                          )}
                        </td>
                        <td className="num">
                          {r.delta_venda_vs_fipe == null ? "—" : formatBRL(r.delta_venda_vs_fipe)}
                        </td>
                        <td className="num">
                          {r.percent_venda_sobre_fipe == null
                            ? "—"
                            : `${Number(r.percent_venda_sobre_fipe).toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%`}
                        </td>
                        <td>
                          {r.fipe_position_label == null || r.fipe_position_label === "" ? "—" : r.fipe_position_label}
                        </td>
                        <td>{formatDurationSeconds(r.stock_seconds)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : null}
          {prof && !profLoading && !profError && (prof.fipe_policy_note || prof.nota) ? (
            <p className="dashboard-foot muted" style={{ fontSize: "0.82rem" }}>
              <span>Notas sobre esta lista</span>
              <HelpTip label="Texto explicativo completo">
                {prof.fipe_policy_note ? <span className="help-tip-block">{prof.fipe_policy_note}</span> : null}
                {prof.nota ? <span className="help-tip-block">{prof.nota}</span> : null}
              </HelpTip>
            </p>
          ) : null}
        </section>
      ) : null}

      {data && !loading && data.nota ? (
        <p className="dashboard-foot">
          <span className="muted" style={{ fontSize: "0.8rem" }}>
            Nota do resumo
          </span>
          <HelpTip label="Detalhe do resumo do painel">{data.nota}</HelpTip>
        </p>
      ) : null}

      <InventoryValueModal
        open={inventoryModalOpen}
        onClose={() => setInventoryModalOpen(false)}
        summary={inventory.data}
      />
    </div>
  );
}
