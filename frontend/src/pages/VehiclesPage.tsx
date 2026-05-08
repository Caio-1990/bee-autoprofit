import { useCallback, useEffect, useState, type MouseEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import { useRevendamaisImport } from "../hooks/useRevendamaisImport";
import { VEHICLE_STATE_LABEL } from "../domain/vehicleState";
import { formatBRL } from "../lib/format";
import type { VehicleOut } from "../types/vehicles";

export function VehiclesPage() {
  const { token } = useAuth();
  const { me } = useAuthMe();
  const canSyncCrm = me?.capabilities?.includes("integrations.manage") === true;
  const navigate = useNavigate();
  const [rows, setRows] = useState<VehicleOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [showCreate, setShowCreate] = useState(false);
  const [brand, setBrand] = useState("");
  const [model, setModel] = useState("");
  const [modelYear, setModelYear] = useState("");
  const [plate, setPlate] = useState("");
  const [purchaseAmount, setPurchaseAmount] = useState("");
  const [plannedSalePrice, setPlannedSalePrice] = useState("");
  const [minSaleMarginPercent, setMinSaleMarginPercent] = useState("5");
  const [createErr, setCreateErr] = useState<string | null>(null);
  const [createSubmitting, setCreateSubmitting] = useState(false);

  const loadList = useCallback(async () => {
    if (!token) {
      return;
    }
    setError(null);
    try {
      const res = await apiJson<VehicleOut[]>("/vehicles", { token });
      setRows(res);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Erro ao listar veículos.");
      setRows([]);
    }
  }, [token]);

  const {
    busy: crmBusy,
    message: crmMsg,
    error: crmErr,
    run: runCrmSync,
    clearFeedback: clearCrmFeedback,
  } = useRevendamaisImport(token, loadList);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  async function handleDeleteVehicle(v: VehicleOut, e: MouseEvent<HTMLButtonElement>) {
    e.preventDefault();
    e.stopPropagation();
    if (!token) {
      return;
    }
    const label = `${v.brand} ${v.model}${v.plate ? ` · ${v.plate}` : ""}`;
    if (!window.confirm(`Excluir o veículo «${label}»? Não é possível se existir venda ou histórico de rateio.`)) {
      return;
    }
    try {
      await apiJson<null>(`/vehicles/${v.id}`, { method: "DELETE", token });
      await loadList();
    } catch (err) {
      window.alert(err instanceof ApiError ? err.message : "Não foi possível excluir.");
    }
  }

  async function submitCreate() {
    if (!token) {
      return;
    }
    setCreateErr(null);
    if (!brand.trim() || !model.trim()) {
      setCreateErr("Marca e modelo são obrigatórios.");
      return;
    }
    setCreateSubmitting(true);
    try {
      const body: Record<string, unknown> = {
        brand: brand.trim(),
        model: model.trim(),
      };
      const y = modelYear.trim();
      if (y) {
        const n = Number.parseInt(y, 10);
        if (Number.isNaN(n)) {
          setCreateErr("Ano do modelo inválido.");
          setCreateSubmitting(false);
          return;
        }
        body.model_year = n;
      }
      if (plate.trim()) {
        body.plate = plate.trim();
      }
      if (purchaseAmount.trim()) {
        body.purchase_amount = purchaseAmount.trim().replace(",", ".");
      }
      const plan = plannedSalePrice.trim().replace(/\s/g, "").replace(",", ".");
      if (plan) {
        body.planned_sale_price = plan;
      }
      if (minSaleMarginPercent.trim()) {
        body.min_sale_margin_percent = minSaleMarginPercent.trim().replace(",", ".");
      }
      const created = await apiJson<VehicleOut>("/vehicles", {
        method: "POST",
        token,
        body: JSON.stringify(body),
      });
      setBrand("");
      setModel("");
      setModelYear("");
      setPlate("");
      setPurchaseAmount("");
      setPlannedSalePrice("");
      setMinSaleMarginPercent("5");
      setShowCreate(false);
      await loadList();
      navigate(`/vehicles/${created.id}`);
    } catch (e) {
      setCreateErr(
        e instanceof ApiError
          ? e.status === 403
            ? "Sem permissão para criar veículos."
            : e.message
          : "Erro ao criar veículo.",
      );
    } finally {
      setCreateSubmitting(false);
    }
  }

  const empty = rows !== null && rows.length === 0;

  return (
    <div className="page vehicles-page">
      <div className="vehicles-page-header">
        <h1>Veículos</h1>
        {rows !== null ? (
          <div className="vehicles-page-actions">
            {canSyncCrm ? (
              <button
                type="button"
                className="btn btn-pill"
                disabled={crmBusy}
                onClick={() => {
                  if (!window.confirm("Sincronizar veículos com o CRM Revendamais?")) {
                    return;
                  }
                  clearCrmFeedback();
                  void runCrmSync();
                }}
              >
                {crmBusy ? "A sincronizar…" : "Sincronizar CRM"}
              </button>
            ) : null}
            <button
              type="button"
              className="btn primary btn-pill"
              onClick={() => {
                setShowCreate((v) => !v);
                setCreateErr(null);
              }}
            >
              {showCreate ? "Fechar" : "Novo veículo"}
            </button>
          </div>
        ) : null}
      </div>

      {error ? <p className="error">{error}</p> : null}
      {crmErr ? <p className="error">{crmErr}</p> : null}
      {crmMsg ? <p className="muted">{crmMsg}</p> : null}
      {rows === null && !error ? <p className="muted">A carregar…</p> : null}

      {showCreate && rows !== null ? (
        <section className="vehicles-create-panel" aria-label="Novo veículo">
          <h2 className="vehicles-create-title">Dados iniciais</h2>
          <p className="muted">
            O veículo fica em <strong>Rascunho</strong>. Indique o <strong>valor de compra no cadastro</strong> se
            quiser que entre no CMV (pode editar depois na ficha). FIPE e estados na ficha.
          </p>
          {createErr ? <p className="error">{createErr}</p> : null}
          <div className="form-row" style={{ marginTop: "0.75rem" }}>
            <label>
              Marca *
              <input value={brand} onChange={(e) => setBrand(e.target.value)} placeholder="ex.: Toyota" />
            </label>
            <label>
              Modelo *
              <input value={model} onChange={(e) => setModel(e.target.value)} placeholder="ex.: Corolla" />
            </label>
            <label>
              Valor de compra no cadastro (R$)
              <input
                value={purchaseAmount}
                onChange={(e) => setPurchaseAmount(e.target.value)}
                placeholder="ex.: 72000 — usado no CMV"
                inputMode="decimal"
              />
            </label>
            <label>
              Margem mínima para sugestão (%)
              <input
                value={minSaleMarginPercent}
                onChange={(e) => setMinSaleMarginPercent(e.target.value)}
                placeholder="5"
                inputMode="decimal"
              />
            </label>
            <label>
              Valor de venda planejado (opcional)
              <input
                value={plannedSalePrice}
                onChange={(e) => setPlannedSalePrice(e.target.value)}
                placeholder="R$ 0,00"
                inputMode="decimal"
                aria-describedby="vehicles-planned-sale-help"
              />
            </label>
          </div>
          <p id="vehicles-planned-sale-help" className="muted" style={{ margin: "0 0 0.5rem", fontSize: "0.85rem" }}>
            Preço que você pretende vender este veículo.
          </p>
          <div className="form-row">
            <label>
              Ano modelo
              <input
                value={modelYear}
                onChange={(e) => setModelYear(e.target.value)}
                placeholder="ex.: 2022"
                inputMode="numeric"
              />
            </label>
            <label>
              Matrícula
              <input value={plate} onChange={(e) => setPlate(e.target.value)} placeholder="Opcional" />
            </label>
            <div className="form-row-actions">
              <button
                type="button"
                className="btn primary btn-pill"
                disabled={createSubmitting}
                onClick={() => void submitCreate()}
              >
                {createSubmitting ? "A criar…" : "Criar e abrir ficha"}
              </button>
            </div>
          </div>
        </section>
      ) : null}

      {empty && !showCreate ? (
        <div className="empty-state-card">
          <p className="empty-state-lead">Ainda não há veículos nesta loja.</p>
          <p className="muted">
            Registe o primeiro stock para aparecer aqui, acompanhar estados, FIPE e CMV na ficha de cada
            unidade.
          </p>
          <button
            type="button"
            className="btn primary btn-pill empty-state-cta"
            onClick={() => {
              setShowCreate(true);
              setCreateErr(null);
            }}
          >
            Criar primeiro veículo
          </button>
        </div>
      ) : null}

      {rows && rows.length > 0 ? (
        <ul className="list vehicles-list">
          {rows.map((v) => (
            <li key={v.id} className="vehicle-list-item">
              <Link to={`/vehicles/${v.id}`} className="vehicle-row-link">
                <span className="vehicle-row-title">
                  <strong>{v.brand}</strong> {v.model}{" "}
                  <span className="vehicle-origin-pill" data-origin={v.imported_from ?? "manual"}>
                    {v.imported_from === "revendamais" ? "CRM" : "Manual"}
                  </span>
                </span>
                <span className="muted vehicle-row-meta">
                  {VEHICLE_STATE_LABEL[v.state] ?? v.state}
                  {v.purchase_amount != null && v.purchase_amount !== "" ? (
                    <span> · compra {formatBRL(v.purchase_amount)}</span>
                  ) : (
                    <span> · compra não informada</span>
                  )}
                  {v.min_sale_total_cost != null ? (
                    <span> · custo total {formatBRL(v.min_sale_total_cost)}</span>
                  ) : null}
                  {v.min_sale_price != null ? (
                    <span> · mínimo venda {formatBRL(v.min_sale_price)}</span>
                  ) : null}
                  {v.planned_sale_price != null && v.planned_sale_price !== "" ? (
                    <span> · planejado {formatBRL(v.planned_sale_price)}</span>
                  ) : (
                    <span> · planejado —</span>
                  )}
                  {v.min_sale_fipe_delta != null ? (
                    <span
                      style={{
                        color: Number(v.min_sale_fipe_delta) >= 0 ? "var(--success)" : "var(--danger)",
                      }}
                    >
                      {" "}
                      · {Number(v.min_sale_fipe_delta) >= 0 ? "✅ FIPE acima" : "⚠️ FIPE abaixo"} (
                      {formatBRL(v.min_sale_fipe_delta)})
                    </span>
                  ) : null}
                </span>
              </Link>
              <div className="vehicle-list-actions">
                <Link to={`/vehicles/${v.id}`} className="btn btn-sm btn-pill">
                  Editar
                </Link>
                <button
                  type="button"
                  className="btn btn-sm btn-pill btn-danger-outline"
                  onClick={(e) => void handleDeleteVehicle(v, e)}
                >
                  Excluir
                </button>
              </div>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
