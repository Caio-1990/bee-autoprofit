import { type FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import { formatBRL } from "../lib/format";
import type { PurchaseSimulationResponse } from "../types/simulator";
import type { VehicleMinSalePrice, VehicleOut } from "../types/vehicles";

const FIPE_CODIGO_RE = /^\d{6}-\d$/;

function formatPercent(value: string | null | undefined): string {
  if (value == null || value === "") {
    return "—";
  }
  const n = Number(value);
  if (!Number.isFinite(n)) {
    return String(value);
  }
  return `${n.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`;
}

function viabilityLabel(v: string): string {
  if (v === "viavel") {
    return "Cenário viável (indicador)";
  }
  if (v === "margem_baixa") {
    return "Margem abaixo do limiar (5% sobre venda)";
  }
  if (v === "prejuizo_estimado") {
    return "Prejuízo estimado no cenário";
  }
  return v;
}

function viabilityColor(v: string): string {
  if (v === "viavel") {
    return "var(--success)";
  }
  if (v === "margem_baixa") {
    return "#d97706";
  }
  if (v === "prejuizo_estimado") {
    return "#dc2626";
  }
  return "var(--muted)";
}

function toDecimalString(raw: string): string | null {
  const t = raw.trim();
  if (!t) {
    return null;
  }
  const n = Number(t.replace(/\s/g, "").replace(",", "."));
  if (!Number.isFinite(n) || n < 0) {
    return null;
  }
  return String(n);
}

export function SimulatorPage() {
  const { token } = useAuth();
  const { me } = useAuthMe();
  const [purchase, setPurchase] = useState("");
  const [additional, setAdditional] = useState("0");
  const [salePrice, setSalePrice] = useState("");
  const [fipePriceManual, setFipePriceManual] = useState("");
  const [fipeCodigo, setFipeCodigo] = useState("");
  const [fipeTabela, setFipeTabela] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<PurchaseSimulationResponse | null>(null);

  const [vehicles, setVehicles] = useState<VehicleOut[] | null>(null);
  const [selectedVehicleId, setSelectedVehicleId] = useState("");
  const [vehicleLoadingMsg, setVehicleLoadingMsg] = useState<string | null>(null);
  const [selectedVehicleData, setSelectedVehicleData] = useState<{
    minSale: VehicleMinSalePrice;
    vehicle: VehicleOut;
  } | null>(null);

  useEffect(() => {
    if (!token) return;
    void apiJson<VehicleOut[]>("/vehicles", { token })
      .then((v) => setVehicles(v))
      .catch(() => setVehicles([]));
  }, [token]);

  async function onSelectVehicle(vehicleId: string) {
    setSelectedVehicleId(vehicleId);
    if (!vehicleId || !token) {
      setVehicleLoadingMsg(null);
      setSelectedVehicleData(null);
      return;
    }
    setVehicleLoadingMsg("A carregar dados do veículo…");
    try {
      const [msp, veh] = await Promise.all([
        apiJson<VehicleMinSalePrice>(`/vehicles/${vehicleId}/min-sale-price`, { token }),
        apiJson<VehicleOut>(`/vehicles/${vehicleId}`, { token }),
      ]);
      const purchaseAmt = Number(msp.purchase_amount_cadastro || "0");
      const directAmt = Number(msp.direct_costs_total || "0");
      const allocatedAmt = Number(msp.allocated_total || "0");
      const additionalAmt = Math.max(0, directAmt + allocatedAmt);
      setPurchase(String(purchaseAmt.toFixed(2)));
      setAdditional(String(additionalAmt.toFixed(2)));
      setSalePrice(String(msp.min_price_5pct_margin));
      setFipePriceManual(msp.reference_fipe_price != null ? String(msp.reference_fipe_price) : "");
      setFipeCodigo(veh.fipe_codigo ?? "");
      setFipeTabela("");
      setResult(null);
      setError(null);
      setSelectedVehicleData({ minSale: msp, vehicle: veh });
      setVehicleLoadingMsg(
        `Pré-preenchido com dados reais: compra ${formatBRL(String(purchaseAmt.toFixed(2)))}, custos diretos ${formatBRL(String(directAmt.toFixed(2)))}, rateio ${formatBRL(String(allocatedAmt.toFixed(2)))}, mínimo sugerido ${formatBRL(msp.min_price_5pct_margin)} (margem ${msp.margin_percent_used}%).`,
      );
    } catch (e) {
      setVehicleLoadingMsg(
        e instanceof ApiError ? e.message : "Não foi possível carregar os dados do veículo.",
      );
      setSelectedVehicleData(null);
    }
  }

  if (me === undefined) {
    return (
      <div className="page">
        <p className="muted">A carregar…</p>
      </div>
    );
  }

  if (!me?.capabilities?.includes("simulator.use")) {
    return (
      <div className="page">
        <h1>Simulador de compra</h1>
        <p className="muted">Não tem permissão para usar o simulador.</p>
        <p className="muted">
          Peça ao gestor da loja para ativar a capacidade <strong>Simulador — Permite usar a ferramenta de
          simulação de vendas</strong> em <Link to="/settings/team">Configurações &gt; Equipa</Link>.
        </p>
      </div>
    );
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);
    if (!token) {
      return;
    }
    const pa = toDecimalString(purchase);
    if (!pa || Number(pa) <= 0) {
      setError("Indique o valor de aquisição (maior que zero).");
      return;
    }
    const sp = toDecimalString(salePrice);
    if (!sp || Number(sp) <= 0) {
      setError("Indique o preço de venda esperado (maior que zero).");
      return;
    }
    const addS = toDecimalString(additional) ?? "0";

    const manual = toDecimalString(fipePriceManual);
    const cod = fipeCodigo.trim();
    if (cod && !FIPE_CODIGO_RE.test(cod)) {
      setError("O código da tabela deve ter o formato ex.: 001004-9 (6 dígitos, hífen, 1 dígito).");
      return;
    }
    if (Number.isFinite(Number(fipeTabela)) && fipeTabela.trim() !== "") {
      const ti = parseInt(fipeTabela, 10);
      if (ti < 1) {
        setError("O número da tabela de referência, se usado, deve ser ≥ 1.");
        return;
      }
    }

    const body: Record<string, unknown> = {
      purchase_amount: pa,
      estimated_additional_costs: addS,
      expected_sale_price: sp,
      reference_fipe_price: manual,
    };
    if (cod) {
      body.fipe_codigo = cod;
    } else {
      body.fipe_codigo = null;
    }
    if (fipeTabela.trim() !== "" && /^\d+$/.test(fipeTabela.trim())) {
      body.fipe_tabela_referencia = parseInt(fipeTabela.trim(), 10);
    } else {
      body.fipe_tabela_referencia = null;
    }

    setLoading(true);
    try {
      const r = await apiJson<PurchaseSimulationResponse>("/simulator/purchase", {
        method: "POST",
        token,
        body: JSON.stringify(body),
      });
      setResult(r);
    } catch (ex) {
      if (ex instanceof ApiError) {
        setError(ex.message);
      } else {
        setError("Falha ao simular.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page">
      <h1>Simulador de compra</h1>
      <p className="muted dashboard-intro">
        <span>Simulação rápida de custo, margem e retorno — sem criar veículo nem movimentos.</span>
        <HelpTip label="O que este simulador faz">
          <span>
            Calcula estimativas com base nos valores que introduzir. Pode comparar com uma referência de mercado
            opcional. <strong>Não</strong> grava nada na loja.
          </span>
        </HelpTip>
      </p>

      {vehicles && vehicles.length > 0 ? (
        <div className="finance-form" style={{ marginBottom: "1.25rem" }}>
          <h2 className="section-title section-title-with-help" style={{ marginTop: 0 }}>
            Pré-preencher com veículo existente
            <HelpTip label="Como funciona">
              <span>
                Selecione um veículo cadastrado para pré-preencher o simulador com os custos atribuídos (CMV +
                rateio acumulado). O preço de venda sugerido usa a margem mínima de 5%. Pode ajustar todos os campos
                depois.
              </span>
            </HelpTip>
          </h2>
          <div className="form-row">
            <label style={{ flex: "2 1 20rem" }}>
              Veículo existente (opcional)
              <select
                value={selectedVehicleId}
                onChange={(e) => void onSelectVehicle(e.target.value)}
              >
                <option value="">— Introduzir manualmente —</option>
                {vehicles.map((v) => (
                  <option key={v.id} value={v.id}>
                    {[v.brand, v.model, v.model_year, v.plate].filter(Boolean).join(" · ")}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {vehicleLoadingMsg ? (
            <p className="muted" style={{ marginTop: "0.4rem", fontSize: "0.88rem" }}>
              {vehicleLoadingMsg}
            </p>
          ) : null}
          {selectedVehicleData ? (
            <div className="kpi-grid" style={{ marginTop: "0.75rem" }}>
              <div className="kpi-card">
                <p className="kpi-label">Compra (cadastro)</p>
                <p className="kpi-value">{formatBRL(selectedVehicleData.minSale.purchase_amount_cadastro)}</p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Custos diretos lançados</p>
                <p className="kpi-value">{formatBRL(selectedVehicleData.minSale.direct_costs_total)}</p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Rateio acumulado</p>
                <p className="kpi-value">{formatBRL(selectedVehicleData.minSale.allocated_total)}</p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Custo total real</p>
                <p className="kpi-value">{formatBRL(selectedVehicleData.minSale.total_cost)}</p>
              </div>
              <div className="kpi-card" style={{ border: "2px solid var(--success)" }}>
                <p className="kpi-label">Preço mínimo sugerido</p>
                <p className="kpi-value" style={{ color: "var(--success)" }}>
                  {formatBRL(selectedVehicleData.minSale.min_price_5pct_margin)}
                </p>
                <p className="muted" style={{ fontSize: "0.78rem" }}>
                  Margem usada: {selectedVehicleData.minSale.margin_percent_used}%
                </p>
              </div>
              {selectedVehicleData.minSale.reference_fipe_price != null ? (
                <div
                  className="kpi-card"
                  style={{
                    border: `2px solid ${Number(selectedVehicleData.minSale.fipe_vs_cost_delta) >= 0 ? "var(--success)" : "var(--danger)"}`,
                  }}
                >
                  <p className="kpi-label">FIPE vs custo total</p>
                  <p
                    className="kpi-value"
                    style={{
                      color: Number(selectedVehicleData.minSale.fipe_vs_cost_delta) >= 0 ? "var(--success)" : "var(--danger)",
                    }}
                  >
                    {Number(selectedVehicleData.minSale.fipe_vs_cost_delta) >= 0 ? "✅ " : "⚠️ "}
                    {formatBRL(selectedVehicleData.minSale.fipe_vs_cost_delta ?? "0")}
                  </p>
                </div>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : null}

      <form className="finance-form" onSubmit={onSubmit}>
        <h2 className="section-title" style={{ marginTop: 0 }}>
          Dados do cenário
        </h2>
        {error ? <p className="error">{error}</p> : null}
        <div className="form-row">
          <label>
            Valor de aquisição (R$) *
            <input
              type="text"
              inputMode="decimal"
              value={purchase}
              onChange={(e) => setPurchase(e.target.value)}
              placeholder="0,00"
              required
            />
          </label>
          <label>
            {selectedVehicleId ? "Despesas + rateio acumulado (R$)" : "Custos adicionais estimados (R$)"}
            <input
              type="text"
              inputMode="decimal"
              value={additional}
              onChange={(e) => setAdditional(e.target.value)}
              placeholder="preparação, documento, alocação, etc."
            />
          </label>
          <label>
            Preço de venda esperado (R$) *
            <input
              type="text"
              inputMode="decimal"
              value={salePrice}
              onChange={(e) => setSalePrice(e.target.value)}
              placeholder="0,00"
              required
            />
          </label>
        </div>
        <h2 className="section-title section-title-with-help" style={{ marginTop: "1.25rem" }}>
          Referência de mercado (opcional)
          <HelpTip label="Preço manual ou código">
            <span>
              Pode <strong>introduzir o preço de referência à mão</strong>, ou deixar esse campo em branco e indicar o{" "}
              <strong>código da tabela</strong> para o sistema buscar o valor actual (como na ficha do veículo). Se
              preencher o preço manual, ele prevalece; com só o código, pode ser necessário indicar tabela ou variante.
            </span>
          </HelpTip>
        </h2>
        <div className="form-row">
          <label>
            Preço de referência manual (R$)
            <input
              type="text"
              inputMode="decimal"
              value={fipePriceManual}
              onChange={(e) => setFipePriceManual(e.target.value)}
            />
          </label>
          <label>
            Código da tabela (se não usa preço manual)
            <input
              value={fipeCodigo}
              onChange={(e) => setFipeCodigo(e.target.value)}
              placeholder="ex.: 001004-9"
            />
          </label>
          <label>
            Número da tabela (opcional)
            <input
              type="text"
              inputMode="numeric"
              value={fipeTabela}
              onChange={(e) => setFipeTabela(e.target.value)}
              placeholder="omite a mais recente"
            />
          </label>
        </div>
        <div style={{ marginTop: "1rem" }}>
          <button type="submit" className="btn primary btn-pill" disabled={loading || !token}>
            {loading ? "A calcular…" : "Simular"}
          </button>
        </div>
      </form>

      {result ? (
        <div style={{ marginTop: "2rem" }}>
          <div
            style={{
              borderLeft: `4px solid ${viabilityColor(result.viability)}`,
              padding: "0.75rem 1rem",
              marginBottom: "1.25rem",
              background: "var(--accent-muted)",
              borderRadius: "0.5rem",
            }}
          >
            <p style={{ margin: 0, fontWeight: 600, color: viabilityColor(result.viability) }}>
              {viabilityLabel(result.viability)}
            </p>
            <p className="muted" style={{ margin: "0.4rem 0 0", fontSize: "0.9rem" }}>
              {result.margin_note}
            </p>
          </div>
          <div className="kpi-grid">
            <div className="kpi-card">
              <p className="kpi-label">Custo total estimado</p>
              <p className="kpi-value">{formatBRL(result.total_estimated_cost)}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Lucro bruto estimado</p>
              <p className="kpi-value">{formatBRL(result.estimated_gross_profit)}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Margem sobre a venda</p>
              <p className="kpi-value">{formatPercent(result.margin_percent_on_sale)}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">ROI sobre o investido</p>
              <p className="kpi-value">{formatPercent(result.roi_percent_on_invested)}</p>
            </div>
          </div>

          {result.fipe_resolvido_via_brasilapi || result.fipe_delta_vs_expected_sale != null ? (
            <div style={{ marginTop: "1.25rem" }}>
              <h2 className="section-title section-title-with-help" style={{ fontSize: "1.05rem" }}>
                Comparação com referência de mercado
                <HelpTip label="Detalhe da consulta de referência">
                  <span>
                    {result.fipe_resolvido_via_brasilapi ? (
                      <>
                        Preço obtido automaticamente a partir do código indicado
                        {result.fipe_codigo_consultado ? ` (${result.fipe_codigo_consultado})` : ""}.{" "}
                        {result.fipe_modelo_resumo ? (
                          <>
                            Modelo: <strong>{result.fipe_modelo_resumo}</strong>.{" "}
                          </>
                        ) : null}
                        {result.fipe_mes_referencia ? <>Mês de referência: {result.fipe_mes_referencia}. </> : null}
                        {result.fipe_variantes_retornadas != null
                          ? `Foram devolvidas ${String(result.fipe_variantes_retornadas)} variações; usa-se a primeira para o valor de referência.`
                          : null}
                      </>
                    ) : (
                      <span>Comparação entre o preço de venda esperado e o valor de referência que indicou.</span>
                    )}
                  </span>
                </HelpTip>
              </h2>
              {result.fipe_delta_vs_expected_sale != null ? (
                <p style={{ marginTop: "0.5rem" }}>
                  Diferença face à referência:{" "}
                  <strong
                    style={{
                      color:
                        Number(result.fipe_delta_vs_expected_sale) < 0
                          ? "var(--error, #dc2626)"
                          : "var(--success)",
                    }}
                  >
                    {formatBRL(result.fipe_delta_vs_expected_sale)}
                  </strong>{" "}
                  (positivo = acima da referência)
                </p>
              ) : null}
              {result.fipe_comparison_note ? (
                <p className="dashboard-foot muted" style={{ fontSize: "0.85rem" }}>
                  <span>Nota</span>
                  <HelpTip label="Nota da comparação">{result.fipe_comparison_note}</HelpTip>
                </p>
              ) : null}
            </div>
          ) : null}

          {result.nota ? (
            <p className="dashboard-foot muted" style={{ marginTop: "1.5rem", fontSize: "0.82rem" }}>
              <span>Nota do resultado</span>
              <HelpTip label="Texto completo">{result.nota}</HelpTip>
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
