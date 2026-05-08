import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import {
  allowedNextStates,
  transitionNeedsReason,
  VEHICLE_STATE_LABEL,
} from "../domain/vehicleState";
import { brApiValorToDecimalString, formatBRL, formatDateTimePtBr, toISODate } from "../lib/format";
import type { FipeMarca, FipeModeloRow, FipePrecoLinha, FipeTabela } from "../types/fipeClient";
import type {
  SaleDetail,
  SaleOut,
  SaleStornoCreate,
  VehicleSaleCloseRequest,
  VehicleSaleCloseResponse,
} from "../types/sales";
import type { EmployeeOut } from "../types/employee";
import type { VehicleCmvSummary, VehicleMinSalePrice, VehicleOut, VehicleTransitionOut } from "../types/vehicles";

type FipeTipo = "carros" | "motos" | "caminhoes";

function marginOverCostLabel(salePrice: string, totalCost: string): string {
  const p = Number(salePrice);
  const c = Number(totalCost);
  if (!Number.isFinite(p) || !Number.isFinite(c) || c <= 0) {
    return "—";
  }
  const pct = ((p - c) / c) * 100;
  return `${new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1, minimumFractionDigits: 1 }).format(pct)}%`;
}

function saleLedgerLabel(tipo: string, category: string | null): string {
  if (category === "estorno_venda") {
    return "Estorno (devolução financeira)";
  }
  if (category === "comissao_pct_venda") {
    return "Comissão % s/ venda";
  }
  if (category === "comissao_pct_lucro") {
    return "Comissão % s/ lucro";
  }
  if (tipo === "receita") {
    return "Receita (venda)";
  }
  if (tipo === "despesa" && category) {
    return category;
  }
  return tipo;
}

export function VehicleDetailPage() {
  const { vehicleId } = useParams<{ vehicleId: string }>();
  const navigate = useNavigate();
  const { token } = useAuth();
  const { me } = useAuthMe();

  const [vehicle, setVehicle] = useState<VehicleOut | null>(null);
  const [transitions, setTransitions] = useState<VehicleTransitionOut[] | null>(null);
  const [cmv, setCmv] = useState<VehicleCmvSummary | null>(null);
  const [cmvForbidden, setCmvForbidden] = useState(false);
  const [minSalePrice, setMinSalePrice] = useState<VehicleMinSalePrice | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [fipeCodigo, setFipeCodigo] = useState("");
  const [refPrice, setRefPrice] = useState("");
  const [refMonth, setRefMonth] = useState("");
  const [saveMsg, setSaveMsg] = useState<string | null>(null);
  const [saveErr, setSaveErr] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [toState, setToState] = useState("");
  const [reason, setReason] = useState("");
  const [transMsg, setTransMsg] = useState<string | null>(null);
  const [transErr, setTransErr] = useState<string | null>(null);
  const [transSubmitting, setTransSubmitting] = useState(false);

  const [saleCompetenceDate, setSaleCompetenceDate] = useState("");
  const [saleTotal, setSaleTotal] = useState("");
  const [saleRevenueStatus, setSaleRevenueStatus] = useState<"pendente" | "recebido">("pendente");
  const [saleDataPagamento, setSaleDataPagamento] = useState("");
  const [saleNotes, setSaleNotes] = useState("");
  const [saleRevenueInstallments, setSaleRevenueInstallments] = useState("");
  const [saleSellerEmployeeId, setSaleSellerEmployeeId] = useState("");
  const [salespeople, setSalespeople] = useState<EmployeeOut[] | null>(null);
  const [saleMsg, setSaleMsg] = useState<string | null>(null);
  const [saleErr, setSaleErr] = useState<string | null>(null);
  const [saleSubmitting, setSaleSubmitting] = useState(false);

  const [fipeTipo, setFipeTipo] = useState<FipeTipo>("carros");
  const [tabelas, setTabelas] = useState<FipeTabela[] | null>(null);
  const [tabelaRef, setTabelaRef] = useState<string>("");
  const [marcas, setMarcas] = useState<FipeMarca[] | null>(null);
  const [marcaValor, setMarcaValor] = useState("");
  const [modelos, setModelos] = useState<FipeModeloRow[] | null>(null);
  const [fipeErr, setFipeErr] = useState<string | null>(null);
  const [precoRows, setPrecoRows] = useState<FipePrecoLinha[] | null>(null);
  const [manualCodigo, setManualCodigo] = useState("");
  const [fipeLoading, setFipeLoading] = useState(false);

  const [editBrand, setEditBrand] = useState("");
  const [editModel, setEditModel] = useState("");
  const [editModelYear, setEditModelYear] = useState("");
  const [editPlate, setEditPlate] = useState("");
  const [editPurchase, setEditPurchase] = useState("");
  const [editPlannedSale, setEditPlannedSale] = useState("");
  const [editMarginPercent, setEditMarginPercent] = useState("5");
  const [editNotes, setEditNotes] = useState("");
  const [coreErr, setCoreErr] = useState<string | null>(null);
  const [coreMsg, setCoreMsg] = useState<string | null>(null);
  const [coreSaving, setCoreSaving] = useState(false);
  const [deleteSubmitting, setDeleteSubmitting] = useState(false);

  const [saleHead, setSaleHead] = useState<SaleOut | null>(null);
  const [saleDetail, setSaleDetail] = useState<SaleDetail | null>(null);
  const [saleDetailErr, setSaleDetailErr] = useState<string | null>(null);
  const [saleDetailLoading, setSaleDetailLoading] = useState(false);
  const [stornoCounterpart, setStornoCounterpart] = useState("");
  const [stornoAmount, setStornoAmount] = useState("");
  const [stornoComp, setStornoComp] = useState("");
  const [stornoPay, setStornoPay] = useState("");
  const [stornoStatus, setStornoStatus] = useState<"pendente" | "pago">("pendente");
  const [stornoDesc, setStornoDesc] = useState("");
  const [stornoErr, setStornoErr] = useState<string | null>(null);
  const [stornoMsg, setStornoMsg] = useState<string | null>(null);
  const [stornoSubmitting, setStornoSubmitting] = useState(false);

  const loadVendidoFinance = useCallback(async () => {
    if (!token || !vehicleId || !vehicle) {
      return;
    }
    if (vehicle.state !== "vendido") {
      setSaleHead(null);
      setSaleDetail(null);
      setSaleDetailErr(null);
      return;
    }
    setSaleDetailLoading(true);
    setSaleDetailErr(null);
    try {
      const head = await apiJson<SaleOut | null>(`/vehicles/${vehicleId}/sale`, { token });
      setSaleHead(head);
      if (head == null) {
        setSaleDetail(null);
        setSaleDetailErr("Venda não encontrada para este veículo (dados inconsistentes).");
        return;
      }
      try {
        const d = await apiJson<SaleDetail>(`/finance/sales/${head.id}`, { token });
        setSaleDetail(d);
        setStornoComp((c) => c || d.sale.sale_competence_date);
        const recs = d.linhas.filter((l) => l.tipo === "receita");
        setStornoCounterpart((p) => (p && recs.some((r) => r.id === p) ? p : recs.length > 0 ? recs[0].id : ""));
      } catch (e) {
        setSaleDetail(null);
        if (e instanceof ApiError && e.status === 403) {
          setSaleDetailErr(
            "Sem permissão para ver o detalhe financeiro da venda (é necessário acesso a finanças).",
          );
        } else {
          setSaleDetailErr(e instanceof ApiError ? e.message : "Erro ao carregar a venda.");
        }
      }
    } catch (e) {
      setSaleHead(null);
      setSaleDetail(null);
      setSaleDetailErr(e instanceof ApiError ? e.message : "Erro ao carregar a venda.");
    } finally {
      setSaleDetailLoading(false);
    }
  }, [token, vehicleId, vehicle]);

  const loadCore = useCallback(async () => {
    if (!token || !vehicleId) {
      return;
    }
    setLoading(true);
    setError(null);
    setCmv(null);
    setCmvForbidden(false);
    setMinSalePrice(null);
    try {
      const [v, tr] = await Promise.all([
        apiJson<VehicleOut>(`/vehicles/${vehicleId}`, { token }),
        apiJson<VehicleTransitionOut[]>(`/vehicles/${vehicleId}/transitions`, { token }),
      ]);
      setVehicle(v);
      setTransitions(tr);
      setFipeCodigo(v.fipe_codigo ?? "");
      setRefPrice(v.reference_fipe_price != null ? String(v.reference_fipe_price) : "");
      setRefMonth(v.fipe_reference_month ?? "");
      try {
        const [c, msp] = await Promise.all([
          apiJson<VehicleCmvSummary>(`/vehicles/${vehicleId}/cmv-summary`, { token }),
          apiJson<VehicleMinSalePrice>(`/vehicles/${vehicleId}/min-sale-price`, { token }),
        ]);
        setCmv(c);
        setMinSalePrice(msp);
      } catch (e) {
        if (e instanceof ApiError && e.status === 403) {
          setCmvForbidden(true);
        }
      }
    } catch (e) {
      setVehicle(null);
      setTransitions(null);
      setError(e instanceof ApiError ? e.message : "Veículo não encontrado.");
    } finally {
      setLoading(false);
    }
  }, [token, vehicleId]);

  useEffect(() => {
    void loadCore();
  }, [loadCore]);

  useEffect(() => {
    void loadVendidoFinance();
  }, [loadVendidoFinance]);

  useEffect(() => {
    if (!vehicle) {
      return;
    }
    setEditBrand(vehicle.brand);
    setEditModel(vehicle.model);
    setEditModelYear(vehicle.model_year != null ? String(vehicle.model_year) : "");
    setEditPlate(vehicle.plate ?? "");
    setEditPurchase(
      vehicle.purchase_amount != null && vehicle.purchase_amount !== ""
        ? String(vehicle.purchase_amount)
        : "",
    );
    setEditPlannedSale(
      vehicle.planned_sale_price != null && vehicle.planned_sale_price !== ""
        ? String(vehicle.planned_sale_price)
        : "",
    );
    setEditMarginPercent(vehicle.min_sale_margin_percent != null ? String(vehicle.min_sale_margin_percent) : "5");
    setEditNotes(vehicle.notes ?? "");
  }, [vehicle?.id, vehicle?.updated_at]);

  useEffect(() => {
    if (vehicle?.state === "disponivel") {
      const d = toISODate(new Date());
      setSaleCompetenceDate(d);
      setSaleTotal("");
      setSaleRevenueStatus("pendente");
      setSaleDataPagamento("");
      setSaleNotes("");
      setSaleSellerEmployeeId("");
      setSaleErr(null);
      setSaleMsg(null);
    }
  }, [vehicle?.id, vehicle?.state]);

  useEffect(() => {
    if (!token || vehicle?.state !== "disponivel" || me?.capabilities?.includes("employees.read") !== true) {
      setSalespeople(null);
      return;
    }
    let c = false;
    (async () => {
      try {
        const list = await apiJson<EmployeeOut[]>("/employees/salespeople", { token });
        if (!c) {
          setSalespeople(list);
        }
      } catch {
        if (!c) {
          setSalespeople([]);
        }
      }
    })();
    return () => {
      c = true;
    };
  }, [token, vehicle?.state, vehicle?.id, me?.capabilities]);

  useEffect(() => {
    if (!token) {
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const tabs = await apiJson<FipeTabela[]>("/fipe/tabelas", { token });
        if (!cancelled) {
          setTabelas(tabs);
        }
      } catch {
        if (!cancelled) {
          setTabelas(null);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [token]);

  useEffect(() => {
    if (!token) {
      return;
    }
    let cancelled = false;
    (async () => {
      setFipeLoading(true);
      setFipeErr(null);
      try {
        const q = new URLSearchParams();
        if (tabelaRef) {
          q.set("tabela_referencia", tabelaRef);
        }
        const qs = q.toString();
        const path = `/fipe/marcas/${fipeTipo}${qs ? `?${qs}` : ""}`;
        const m = await apiJson<FipeMarca[]>(path, { token });
        if (!cancelled) {
          setMarcas(m);
          setMarcaValor("");
          setModelos(null);
        }
      } catch (e) {
        if (!cancelled) {
          setMarcas(null);
          setFipeErr(e instanceof ApiError ? e.message : "Erro ao carregar marcas FIPE.");
        }
      } finally {
        if (!cancelled) {
          setFipeLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [token, fipeTipo, tabelaRef]);

  useEffect(() => {
    if (!token || !marcaValor) {
      setModelos(null);
      return;
    }
    const codigoMarca = Number.parseInt(marcaValor, 10);
    if (Number.isNaN(codigoMarca)) {
      setModelos(null);
      return;
    }
    let cancelled = false;
    (async () => {
      setFipeLoading(true);
      setFipeErr(null);
      try {
        const q = new URLSearchParams();
        if (tabelaRef) {
          q.set("tabela_referencia", tabelaRef);
        }
        const qs = q.toString();
        const rows = await apiJson<FipeModeloRow[]>(
          `/fipe/veiculos/${fipeTipo}/${codigoMarca}${qs ? `?${qs}` : ""}`,
          { token },
        );
        if (!cancelled) {
          setModelos(rows);
        }
      } catch (e) {
        if (!cancelled) {
          setModelos(null);
          setFipeErr(e instanceof ApiError ? e.message : "Erro ao carregar modelos FIPE.");
        }
      } finally {
        if (!cancelled) {
          setFipeLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [token, fipeTipo, marcaValor, tabelaRef]);

  async function saveFipeFields() {
    if (!token || !vehicleId) {
      return;
    }
    setSaveMsg(null);
    setSaveErr(null);
    setSaving(true);
    try {
      const body: Record<string, unknown> = {
        fipe_codigo: fipeCodigo.trim() || null,
        fipe_reference_month: refMonth.trim() || null,
      };
      if (refPrice.trim()) {
        body.reference_fipe_price = refPrice.trim().replace(",", ".");
      } else {
        body.reference_fipe_price = null;
      }
      const v = await apiJson<VehicleOut>(`/vehicles/${vehicleId}`, {
        method: "PATCH",
        token,
        body: JSON.stringify(body),
      });
      setVehicle(v);
      try {
        const msp = await apiJson<VehicleMinSalePrice>(`/vehicles/${vehicleId}/min-sale-price`, { token });
        setMinSalePrice(msp);
      } catch {
        // atualização best-effort do bloco de preço mínimo
      }
      setSaveMsg("Referência FIPE actualizada.");
    } catch (e) {
      setSaveErr(e instanceof ApiError ? e.message : "Erro ao guardar.");
    } finally {
      setSaving(false);
    }
  }

  async function runTransition() {
    if (!token || !vehicleId || !toState) {
      return;
    }
    setTransErr(null);
    setTransMsg(null);
    if (transitionNeedsReason(toState) && !reason.trim()) {
      setTransErr("Indique o motivo ao mudar para «Em preparação».");
      return;
    }
    setTransSubmitting(true);
    try {
      const v = await apiJson<VehicleOut>(`/vehicles/${vehicleId}/transition`, {
        method: "POST",
        token,
        body: JSON.stringify({
          to_state: toState,
          reason: reason.trim() || null,
        }),
      });
      setVehicle(v);
      setReason("");
      setToState("");
      setTransMsg("Estado actualizado.");
      const tr = await apiJson<VehicleTransitionOut[]>(`/vehicles/${vehicleId}/transitions`, {
        token,
      });
      setTransitions(tr);
    } catch (e) {
      setTransErr(e instanceof ApiError ? e.message : "Transição inválida.");
    } finally {
      setTransSubmitting(false);
    }
  }

  async function saveVehicleCore() {
    if (!token || !vehicleId) {
      return;
    }
    setCoreErr(null);
    setCoreMsg(null);
    const y = editModelYear.trim();
    let modelYear: number | null = null;
    if (y !== "") {
      const n = Number.parseInt(y, 10);
      if (Number.isNaN(n)) {
        setCoreErr("Ano do modelo inválido.");
        return;
      }
      modelYear = n;
    }
    if (!editBrand.trim() || !editModel.trim()) {
      setCoreErr("Marca e modelo são obrigatórios.");
      return;
    }
    setCoreSaving(true);
    try {
      const p = editPurchase.trim().replace(/\s/g, "").replace(",", ".");
      const plan = editPlannedSale.trim().replace(/\s/g, "").replace(",", ".");
      const m = editMarginPercent.trim().replace(/\s/g, "").replace(",", ".");
      const body: Record<string, unknown> = {
        brand: editBrand.trim(),
        model: editModel.trim(),
        model_year: modelYear,
        plate: editPlate.trim() || null,
        purchase_amount: p === "" ? null : p,
        planned_sale_price: plan === "" ? null : plan,
        min_sale_margin_percent: m === "" ? "5" : m,
        notes: editNotes.trim() || null,
      };
      const v = await apiJson<VehicleOut>(`/vehicles/${vehicleId}`, {
        method: "PATCH",
        token,
        body: JSON.stringify(body),
      });
      setVehicle(v);
      setCoreMsg("Dados do veículo guardados.");
      try {
        const [c, msp] = await Promise.all([
          apiJson<VehicleCmvSummary>(`/vehicles/${vehicleId}/cmv-summary`, { token }),
          apiJson<VehicleMinSalePrice>(`/vehicles/${vehicleId}/min-sale-price`, { token }),
        ]);
        setCmv(c);
        setMinSalePrice(msp);
        setCmvForbidden(false);
      } catch (e) {
        if (e instanceof ApiError && e.status === 403) {
          setCmvForbidden(true);
        }
      }
    } catch (e) {
      setCoreErr(e instanceof ApiError ? e.message : "Erro ao guardar.");
    } finally {
      setCoreSaving(false);
    }
  }

  async function deleteVehicle() {
    if (!token || !vehicleId || !vehicle) {
      return;
    }
    const label = `${vehicle.brand} ${vehicle.model}${vehicle.plate ? ` · ${vehicle.plate}` : ""}`;
    if (
      !window.confirm(
        `Excluir definitivamente «${label}»? Não é possível se existir venda registada ou linhas de rateio mensal.`,
      )
    ) {
      return;
    }
    setDeleteSubmitting(true);
    setCoreErr(null);
    try {
      await apiJson<null>(`/vehicles/${vehicleId}`, { method: "DELETE", token });
      navigate("/vehicles");
    } catch (e) {
      setCoreErr(e instanceof ApiError ? e.message : "Não foi possível excluir.");
    } finally {
      setDeleteSubmitting(false);
    }
  }

  async function submitSale() {
    if (!token || !vehicleId || !vehicle || vehicle.state !== "disponivel") {
      return;
    }
    setSaleErr(null);
    setSaleMsg(null);
    const totalNorm = saleTotal.trim().replace(/\s/g, "").replace(",", ".");
    const totalNum = Number(totalNorm);
    if (!totalNorm || Number.isNaN(totalNum) || totalNum <= 0) {
      setSaleErr("Indique o valor total da venda (maior que zero).");
      return;
    }
    if (!saleCompetenceDate) {
      setSaleErr("Indique a data de competência da venda.");
      return;
    }
    if (saleRevenueStatus === "recebido" && !saleDataPagamento.trim()) {
      setSaleErr("Receita «Recebido» exige data de pagamento/recebimento.");
      return;
    }
    if (saleRevenueStatus === "pendente" && saleDataPagamento.trim()) {
      setSaleErr("Para receita pendente, deixe a data de pagamento em branco.");
      return;
    }
    let installments: number | undefined;
    if (saleRevenueInstallments.trim() !== "") {
      const ni = Number.parseInt(saleRevenueInstallments.trim(), 10);
      if (!Number.isFinite(ni) || ni < 2 || ni > 120) {
        setSaleErr("Parcelas da receita: indique um número entre 2 e 120 ou deixe em branco.");
        return;
      }
      installments = ni;
    }
    setSaleSubmitting(true);
    try {
      const body: VehicleSaleCloseRequest = {
        sale_competence_date: saleCompetenceDate,
        total_amount: totalNorm,
        data_pagamento: saleRevenueStatus === "recebido" ? saleDataPagamento.trim() : null,
        revenue_status: saleRevenueStatus,
        notes: saleNotes.trim() || null,
        seller_user_id: null,
        ...(saleSellerEmployeeId.trim()
          ? { seller_employee_id: saleSellerEmployeeId.trim() }
          : { seller_employee_id: null }),
        ...(installments !== undefined ? { revenue_installments: installments } : {}),
      };
      const res = await apiJson<VehicleSaleCloseResponse>(`/vehicles/${vehicleId}/sale`, {
        method: "POST",
        token,
        body: JSON.stringify(body),
      });
      setSaleMsg(
        installments !== undefined
          ? `Venda registada (${installments} parcelas de receita; ref. ${res.sale.id.slice(0, 8)}…). Estado: vendido.`
          : `Venda registada (ref. ${res.sale.id.slice(0, 8)}…). Estado: vendido.`,
      );
      setSaleRevenueInstallments("");
      const [v, tr] = await Promise.all([
        apiJson<VehicleOut>(`/vehicles/${vehicleId}`, { token }),
        apiJson<VehicleTransitionOut[]>(`/vehicles/${vehicleId}/transitions`, { token }),
      ]);
      setVehicle(v);
      setTransitions(tr);
      try {
        const [c, msp] = await Promise.all([
          apiJson<VehicleCmvSummary>(`/vehicles/${vehicleId}/cmv-summary`, { token }),
          apiJson<VehicleMinSalePrice>(`/vehicles/${vehicleId}/min-sale-price`, { token }),
        ]);
        setCmv(c);
        setMinSalePrice(msp);
      } catch (e) {
        if (e instanceof ApiError && e.status === 403) {
          setCmvForbidden(true);
        }
      }
    } catch (e) {
      setSaleErr(e instanceof ApiError ? e.message : "Não foi possível registar a venda.");
    } finally {
      setSaleSubmitting(false);
    }
  }

  async function submitStorno() {
    if (!token || !saleHead) {
      return;
    }
    setStornoErr(null);
    setStornoMsg(null);
    if (!stornoCounterpart) {
      setStornoErr("Escolha a linha de receita a estornar.");
      return;
    }
    const a = stornoAmount.trim().replace(/\s/g, "").replace(",", ".");
    const n = Number(a);
    if (!a || Number.isNaN(n) || n <= 0) {
      setStornoErr("Indique o montante a estornar (maior que zero).");
      return;
    }
    if (!stornoComp) {
      setStornoErr("Indique a competência do estorno.");
      return;
    }
    if (stornoStatus === "pago" && !stornoPay.trim()) {
      setStornoErr("Com estado «Pago», indique a data de pagamento.");
      return;
    }
    if (stornoStatus === "pendente" && stornoPay.trim()) {
      setStornoErr("Para estorno pendente, deixe a data de pagamento em branco.");
      return;
    }
    const body: SaleStornoCreate = {
      counterpart_entry_id: stornoCounterpart,
      amount: a,
      data_competencia: stornoComp,
      data_pagamento: stornoStatus === "pago" ? stornoPay.trim() : null,
      status: stornoStatus,
      description: stornoDesc.trim() || null,
    };
    setStornoSubmitting(true);
    try {
      await apiJson<unknown>(`/finance/sales/${saleHead.id}/storno`, {
        method: "POST",
        token,
        body: JSON.stringify(body),
      });
      setStornoMsg(
        "Estorno registado. O veículo permanece «Vendido»; o saldo da receita fica coerente com o total estornado.",
      );
      setStornoAmount("");
      await loadVendidoFinance();
    } catch (e) {
      if (e instanceof ApiError && e.status === 403) {
        setStornoErr("Sem permissão para registar estorno (escritura no financeiro).");
      } else {
        setStornoErr(
          e instanceof ApiError
            ? e.message
            : e instanceof Error
              ? e.message
              : "Não foi possível registar o estorno.",
        );
      }
    } finally {
      setStornoSubmitting(false);
    }
  }

  async function consultarPreco(codigo: string) {
    if (!token || !codigo.trim()) {
      return;
    }
    setFipeErr(null);
    setPrecoRows(null);
    setFipeLoading(true);
    try {
      const q = new URLSearchParams();
      if (tabelaRef) {
        q.set("tabela_referencia", tabelaRef);
      }
      const qs = q.toString();
      const rows = await apiJson<FipePrecoLinha[]>(
        `/fipe/preco/${encodeURIComponent(codigo.trim())}${qs ? `?${qs}` : ""}`,
        { token },
      );
      setPrecoRows(rows);
    } catch (e) {
      setPrecoRows(null);
      setFipeErr(e instanceof ApiError ? e.message : "Erro na consulta FIPE.");
    } finally {
      setFipeLoading(false);
    }
  }

  async function consultarVariantesPorModelo(marcaId: number, modeloId: number) {
    if (!token) {
      return;
    }
    setFipeErr(null);
    setPrecoRows(null);
    setFipeLoading(true);
    try {
      const q = new URLSearchParams();
      if (tabelaRef) {
        q.set("tabela_referencia", tabelaRef);
      }
      const qs = q.toString();
      const rows = await apiJson<FipePrecoLinha[]>(
        `/fipe/variantes/${fipeTipo}/${marcaId}/${modeloId}${qs ? `?${qs}` : ""}`,
        { token },
      );
      setPrecoRows(rows);
    } catch (e) {
      setPrecoRows(null);
      setFipeErr(e instanceof ApiError ? e.message : "Erro ao listar variantes FIPE.");
    } finally {
      setFipeLoading(false);
    }
  }

  function aplicarLinhaPreco(row: FipePrecoLinha) {
    setFipeCodigo(row.codigoFipe);
    setRefMonth(row.mesReferencia?.trim() ?? "");
    const dec = brApiValorToDecimalString(row.valor);
    setRefPrice(dec ?? "");
  }

  const nextOptions = vehicle
    ? allowedNextStates(vehicle.state).filter((s) => !(vehicle.state === "disponivel" && s === "vendido"))
    : [];
  const terminal = vehicle && (vehicle.state === "vendido" || vehicle.state === "cancelado");

  if (!vehicleId) {
    return (
      <div className="page">
        <p className="error">Identificador em falta.</p>
      </div>
    );
  }

  return (
    <div className="page vehicle-detail">
      <p className="back-row">
        <Link to="/vehicles">← Veículos</Link>
      </p>
      {loading ? <p className="muted">A carregar…</p> : null}
      {error ? <p className="error">{error}</p> : null}

      {vehicle && !loading ? (
        <>
          <header className="vehicle-detail-header">
            <h1>
              {vehicle.brand} {vehicle.model}
            </h1>
            <span className={`state-pill state-pill--${vehicle.state}`}>
              {VEHICLE_STATE_LABEL[vehicle.state] ?? vehicle.state}
            </span>
          </header>
          {vehicle.imported_from === "revendamais" ? (
            <p className="muted" style={{ margin: "-0.35rem 0 1rem", fontSize: "0.9rem" }}>
              Importado do Revendamais
              {vehicle.last_import_sync
                ? ` em ${formatDateTimePtBr(vehicle.last_import_sync)}`
                : ""}
              {vehicle.external_reference ? ` · Código no CRM: ${vehicle.external_reference}` : ""}
            </p>
          ) : null}

          <section className="detail-section vehicle-core-section">
            <h2>Dados do veículo e valor de compra</h2>
            <p className="muted" style={{ marginTop: 0, fontSize: "0.85rem" }}>
              O <strong>valor de compra no cadastro</strong> soma-se às despesas ligadas ao veículo no CMV.
              Evite duplicar: ou o valor aqui ou um lançamento na categoria «compra», não ambos.
            </p>
            {coreErr ? <p className="error">{coreErr}</p> : null}
            {coreMsg ? <p className="muted">{coreMsg}</p> : null}
            <div className="form-row" style={{ marginTop: "0.75rem", flexWrap: "wrap" }}>
              <label>
                Marca
                <input value={editBrand} onChange={(e) => setEditBrand(e.target.value)} />
              </label>
              <label>
                Modelo
                <input value={editModel} onChange={(e) => setEditModel(e.target.value)} />
              </label>
              <label>
                Ano modelo
                <input
                  value={editModelYear}
                  onChange={(e) => setEditModelYear(e.target.value)}
                  placeholder="opcional"
                  inputMode="numeric"
                />
              </label>
              <label>
                Matrícula
                <input value={editPlate} onChange={(e) => setEditPlate(e.target.value)} placeholder="opcional" />
              </label>
              <label>
                Valor de compra no cadastro (R$)
                <input
                  value={editPurchase}
                  onChange={(e) => setEditPurchase(e.target.value)}
                  placeholder="ex.: 72000"
                  inputMode="decimal"
                />
              </label>
              <label>
                Margem mínima para sugestão (%)
                <input
                  value={editMarginPercent}
                  onChange={(e) => setEditMarginPercent(e.target.value)}
                  placeholder="5"
                  inputMode="decimal"
                />
              </label>
            </div>
            <div className="form-row" style={{ marginTop: "0.75rem", flexWrap: "wrap" }}>
              <label style={{ flex: "1 1 18rem", minWidth: "14rem" }}>
                Valor de venda planejado (opcional)
                <input
                  value={editPlannedSale}
                  onChange={(e) => setEditPlannedSale(e.target.value)}
                  placeholder="R$ 0,00"
                  inputMode="decimal"
                  aria-describedby="planned-sale-help"
                />
              </label>
            </div>
            <p id="planned-sale-help" className="muted" style={{ margin: "0.25rem 0 0", fontSize: "0.85rem" }}>
              Preço que você pretende vender este veículo (não substitui o valor real na venda).
            </p>
            <div className="form-row" style={{ marginTop: "0.75rem" }}>
              <label style={{ flex: 1, minWidth: "12rem" }}>
                Notas internas
                <input value={editNotes} onChange={(e) => setEditNotes(e.target.value)} placeholder="opcional" />
              </label>
            </div>
            <div className="vehicle-core-actions">
              <button
                type="button"
                className="btn primary btn-pill"
                disabled={coreSaving}
                onClick={() => void saveVehicleCore()}
              >
                {coreSaving ? "A guardar…" : "Guardar dados"}
              </button>
              <button
                type="button"
                className="btn btn-pill btn-danger-outline"
                disabled={deleteSubmitting}
                onClick={() => void deleteVehicle()}
              >
                {deleteSubmitting ? "A excluir…" : "Excluir veículo"}
              </button>
            </div>
          </section>

          {vehicle.state === "disponivel" ? (
            <section className="detail-section" aria-label="Registar venda">
              <h2>Registar venda</h2>
              <p className="muted">
                Fecha a venda com receita na competência indicada e passa o veículo para «Vendido». Use esta
                opção em vez da transição manual para «Vendido» (garante lançamentos e comissões conforme
                configuração da loja). Opcionalmente divida a <strong>receita</strong> em parcelas mensais
                (mesmo dia em meses seguintes); a 1.ª segue o estado e a data de recebimento abaixo, as
                demais ficam pendentes.
              </p>
              {saleErr ? <p className="error">{saleErr}</p> : null}
              {saleMsg ? <p className="muted">{saleMsg}</p> : null}
              <div className="form-row" style={{ marginTop: "0.75rem", flexWrap: "wrap" }}>
                {salespeople != null && salespeople.length > 0 ? (
                  <label>
                    Vendedor responsável (opcional)
                    <select
                      value={saleSellerEmployeeId}
                      onChange={(e) => setSaleSellerEmployeeId(e.target.value)}
                    >
                      <option value="">— Utilizador autenticado (padrão) —</option>
                      {salespeople.map((s) => (
                        <option key={s.id} value={s.id}>
                          {s.full_name}
                        </option>
                      ))}
                    </select>
                  </label>
                ) : null}
                <label>
                  Competência da venda
                  <input
                    type="date"
                    value={saleCompetenceDate}
                    onChange={(e) => setSaleCompetenceDate(e.target.value)}
                  />
                </label>
                <label>
                  Valor total (R$)
                  <input
                    value={saleTotal}
                    onChange={(e) => setSaleTotal(e.target.value)}
                    placeholder="ex.: 89500 ou 89.500,00"
                    inputMode="decimal"
                  />
                </label>
                <label>
                  Parcelas da receita (opc.)
                  <input
                    value={saleRevenueInstallments}
                    onChange={(e) => setSaleRevenueInstallments(e.target.value)}
                    placeholder="vazio = 1; ex.: 12"
                    inputMode="numeric"
                    min={2}
                    max={120}
                  />
                </label>
                <label>
                  Estado da receita
                  <select
                    value={saleRevenueStatus}
                    onChange={(e) => setSaleRevenueStatus(e.target.value as "pendente" | "recebido")}
                  >
                    <option value="pendente">Pendente (a receber)</option>
                    <option value="recebido">Recebido (quitado)</option>
                  </select>
                </label>
                {saleRevenueStatus === "recebido" ? (
                  <label>
                    Data recebimento / pagamento
                    <input
                      type="date"
                      value={saleDataPagamento}
                      onChange={(e) => setSaleDataPagamento(e.target.value)}
                    />
                  </label>
                ) : null}
                <label style={{ flex: "1 1 14rem", minWidth: "12rem" }}>
                  Notas (opcional)
                  <input
                    value={saleNotes}
                    onChange={(e) => setSaleNotes(e.target.value)}
                    placeholder="Observações na transição e na venda"
                  />
                </label>
                <button
                  type="button"
                  className="btn primary btn-pill"
                  disabled={saleSubmitting}
                  onClick={() => void submitSale()}
                >
                  {saleSubmitting ? "A registar…" : "Registar venda"}
                </button>
              </div>
            </section>
          ) : null}

          {vehicle.state === "vendido" ? (
            <section className="detail-section" aria-label="Venda e estornos">
              <h2 className="section-title section-title-with-help" style={{ marginTop: 0 }}>
                Venda e estornos (financeiro)
                <HelpTip label="Como o estorno se relaciona com a venda">
                  <span>
                    O estorno <strong>não</strong> anula a venda do veículo: a ficha mantém-se como vendida. O estorno
                    regista um ajuste financeiro (caixa e resultados), sem reverter o estado do veículo.
                  </span>
                </HelpTip>
              </h2>
              {saleHead ? (
                <p className="muted" style={{ marginTop: 0, fontSize: "0.9rem" }}>
                  <strong>Valor de venda planejado:</strong>{" "}
                  {vehicle.planned_sale_price != null && vehicle.planned_sale_price !== "" ? (
                    formatBRL(vehicle.planned_sale_price)
                  ) : (
                    <span>Não definido</span>
                  )}
                  {" · "}
                  <strong>Vendido por:</strong> {formatBRL(saleHead.total_amount)}
                  {minSalePrice ? (
                    <>
                      <br />
                      <span>
                        {vehicle.planned_sale_price != null && vehicle.planned_sale_price !== "" ? (
                          <>
                            Margem planejada (sobre custo total):{" "}
                            {marginOverCostLabel(vehicle.planned_sale_price, minSalePrice.total_cost)} ·{" "}
                          </>
                        ) : null}
                        Margem real (sobre custo total):{" "}
                        {marginOverCostLabel(saleHead.total_amount, minSalePrice.total_cost)}
                      </span>
                    </>
                  ) : null}
                </p>
              ) : null}
              {saleDetailLoading ? <p className="muted">A carregar venda…</p> : null}
              {saleDetailErr ? <p className="error">{saleDetailErr}</p> : null}
              {saleHead && !saleDetail && !saleDetailLoading ? (
                <p className="muted">
                  Resumo: venda <code>{saleHead.id}</code> · competência {saleHead.sale_competence_date} · total{" "}
                  {formatBRL(saleHead.total_amount)}.
                </p>
              ) : null}
              {saleDetail ? (
                <>
                  {saleDetail.tem_estorno ? (
                    <p
                      className="muted"
                      style={{
                        marginTop: 0,
                        color: "var(--danger)",
                        background: "var(--danger-bg)",
                        padding: "0.4rem 0.65rem",
                        borderRadius: "var(--radius-sm)",
                        fontSize: "0.85rem",
                      }}
                    >
                      Existem estornos vinculados a esta venda; total de estornos:{" "}
                      {formatBRL(saleDetail.total_estornos)}.
                    </p>
                  ) : (
                    <p className="muted" style={{ marginTop: 0, fontSize: "0.85rem" }}>
                      Ainda sem estornos para esta venda.
                    </p>
                  )}
                  <div className="kpi-grid" style={{ marginTop: "0.75rem" }}>
                    <div className="kpi-card">
                      <p className="kpi-label">Receitas (lanç.)</p>
                      <p className="kpi-value">{formatBRL(saleDetail.total_receitas)}</p>
                    </div>
                    <div className="kpi-card">
                      <p className="kpi-label">Comissões</p>
                      <p className="kpi-value">{formatBRL(saleDetail.total_comissoes)}</p>
                    </div>
                    <div className="kpi-card">
                      <p className="kpi-label">Estornos</p>
                      <p className="kpi-value" style={{ color: "var(--danger)" }}>
                        {formatBRL(saleDetail.total_estornos)}
                      </p>
                    </div>
                  </div>
                  {saleDetail.linhas.length > 0 ? (
                    <div className="data-table-wrap" style={{ marginTop: "0.75rem" }}>
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Tipo</th>
                            <th className="num">Montante</th>
                            <th>ID (ref.)</th>
                          </tr>
                        </thead>
                        <tbody>
                          {saleDetail.linhas.map((ln) => {
                            const isSt = ln.category === "estorno_venda";
                            return (
                              <tr key={ln.id} className={isSt ? "row-loss" : undefined}>
                                <td>
                                  {saleLedgerLabel(ln.tipo, ln.category)}
                                  {ln.counterpart_entry_id ? (
                                    <span
                                      className="muted"
                                      style={{ display: "block", fontSize: "0.75rem" }}
                                    >
                                      contrapartida: {ln.counterpart_entry_id.slice(0, 8)}…
                                    </span>
                                  ) : null}
                                </td>
                                <td className="num">{formatBRL(ln.amount)}</td>
                                <td>
                                  <code style={{ fontSize: "0.8rem" }}>{ln.id.slice(0, 8)}…</code>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  ) : null}
                  {saleDetail.linhas.some((l) => l.tipo === "receita") ? (
                    <div style={{ marginTop: "1.25rem" }}>
                      <h3 className="section-title" style={{ fontSize: "1.05rem" }}>
                        Registar estorno
                      </h3>
                      <p className="muted" style={{ fontSize: "0.8rem" }}>
                        Escolha a <strong>receita de venda</strong> a corrigir (várias, se a venda tiver
                        parcelas) e o montante até ao saldo ainda estornável desse lançamento.
                      </p>
                      {stornoErr ? <p className="error">{stornoErr}</p> : null}
                      {stornoMsg ? <p className="muted">{stornoMsg}</p> : null}
                      <div className="form-row" style={{ flexWrap: "wrap", marginTop: "0.5rem" }}>
                        <label>
                          Receita (contrapartida)
                          <select
                            value={stornoCounterpart}
                            onChange={(e) => setStornoCounterpart(e.target.value)}
                          >
                            <option value="">—</option>
                            {saleDetail.linhas
                              .filter((l) => l.tipo === "receita")
                              .map((l) => (
                                <option key={l.id} value={l.id}>
                                  {l.id.slice(0, 8)}… — {formatBRL(l.amount)} —{" "}
                                  {saleLedgerLabel(l.tipo, l.category)}
                                </option>
                              ))}
                          </select>
                        </label>
                        <label>
                          Montante a estornar (R$)
                          <input
                            value={stornoAmount}
                            onChange={(e) => setStornoAmount(e.target.value)}
                            inputMode="decimal"
                            placeholder="ex.: 1000"
                          />
                        </label>
                        <label>
                          Competência
                          <input
                            type="date"
                            value={stornoComp}
                            onChange={(e) => setStornoComp(e.target.value)}
                          />
                        </label>
                        <label>
                          Estado
                          <select
                            value={stornoStatus}
                            onChange={(e) => setStornoStatus(e.target.value as "pendente" | "pago")}
                          >
                            <option value="pendente">Pendente</option>
                            <option value="pago">Pago (caixa na data abaixo)</option>
                          </select>
                        </label>
                        {stornoStatus === "pago" ? (
                          <label>
                            Data de pagamento
                            <input
                              type="date"
                              value={stornoPay}
                              onChange={(e) => setStornoPay(e.target.value)}
                            />
                          </label>
                        ) : null}
                        <label style={{ flex: "1 1 14rem", minWidth: "12rem" }}>
                          Nota (opcional)
                          <input
                            value={stornoDesc}
                            onChange={(e) => setStornoDesc(e.target.value)}
                            placeholder="Motivo do estorno / devolução"
                          />
                        </label>
                        <button
                          type="button"
                          className="btn primary btn-pill"
                          disabled={stornoSubmitting}
                          onClick={() => void submitStorno()}
                        >
                          {stornoSubmitting ? "A registar…" : "Registar estorno"}
                        </button>
                      </div>
                    </div>
                  ) : null}
                  {saleDetail.nota ? (
                    <p className="muted" style={{ fontSize: "0.75rem", marginTop: "0.75rem" }}>
                      {saleDetail.nota}
                    </p>
                  ) : null}
                </>
              ) : null}
            </section>
          ) : null}

          {!terminal ? (
            <section className="detail-section">
              <h2>Mudar estado</h2>
              <p className="muted">
                Só são permitidas transições válidas para a operação. «Em preparação» exige motivo.
                {vehicle.state === "disponivel"
                  ? " «Vendido» não aparece aqui: use «Registar venda» acima."
                  : ""}
              </p>
              {transMsg ? <p className="muted">{transMsg}</p> : null}
              {transErr ? <p className="error">{transErr}</p> : null}
              <div className="form-row" style={{ marginTop: "0.75rem" }}>
                <label>
                  Novo estado
                  <select value={toState} onChange={(e) => setToState(e.target.value)}>
                    <option value="">—</option>
                    {nextOptions.map((s) => (
                      <option key={s} value={s}>
                        {VEHICLE_STATE_LABEL[s] ?? s}
                      </option>
                    ))}
                  </select>
                </label>
                {toState && transitionNeedsReason(toState) ? (
                  <label style={{ flex: 1, minWidth: "12rem" }}>
                    Motivo
                    <input
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                      placeholder="Obrigatório"
                    />
                  </label>
                ) : null}
                <button
                  type="button"
                  className="btn primary btn-pill"
                  disabled={!toState || transSubmitting}
                  onClick={() => void runTransition()}
                >
                  {transSubmitting ? "A aplicar…" : "Aplicar transição"}
                </button>
              </div>
            </section>
          ) : null}

          <section className="detail-section">
            <h2>Referência FIPE na ficha</h2>
            <p className="muted">Valores indicativos; ajuste antes de guardar.</p>
            {saveErr ? <p className="error">{saveErr}</p> : null}
            {saveMsg ? <p className="muted">{saveMsg}</p> : null}
            <div className="form-row">
              <label>
                Código FIPE
                <input value={fipeCodigo} onChange={(e) => setFipeCodigo(e.target.value)} />
              </label>
              <label>
                Preço referência (R$)
                <input value={refPrice} onChange={(e) => setRefPrice(e.target.value)} placeholder="ex.: 45000" />
              </label>
              <label>
                Mês referência
                <input
                  value={refMonth}
                  onChange={(e) => setRefMonth(e.target.value)}
                  placeholder="ex.: abril/2026"
                />
              </label>
              <button
                type="button"
                className="btn primary btn-pill"
                disabled={saving}
                onClick={() => void saveFipeFields()}
              >
                {saving ? "A guardar…" : "Guardar na ficha"}
              </button>
            </div>
          </section>

          <section className="detail-section">
            <h2>Assistente FIPE</h2>
            <p className="muted">
              Tabela FIPE via API pública (por defeito Parallelum / fipe.online). Escolha tabela (opcional),
              tipo e marca; em «Modelo», «Variantes» lista anos/combustíveis quando o servidor expõe id interno,
              ou «Consultar» quando houver código FIPE na linha. Pode sempre usar «Referência FIPE na ficha»
              (manual).
            </p>
            {fipeErr ? <p className="error">{fipeErr}</p> : null}
            <div className="form-row">
              <label>
                Tipo
                <select
                  value={fipeTipo}
                  onChange={(e) => setFipeTipo(e.target.value as FipeTipo)}
                >
                  <option value="carros">Carros</option>
                  <option value="motos">Motos</option>
                  <option value="caminhoes">Camiões</option>
                </select>
              </label>
              <label>
                Tabela ref.
                <select
                  value={tabelaRef}
                  onChange={(e) => setTabelaRef(e.target.value)}
                >
                  <option value="">Mais recente</option>
                  {(tabelas ?? []).map((t) => (
                    <option key={t.codigo} value={String(t.codigo)}>
                      {t.mes?.trim()} ({t.codigo})
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Marca
                <select
                  value={marcaValor}
                  onChange={(e) => setMarcaValor(e.target.value)}
                  disabled={!marcas?.length}
                >
                  <option value="">—</option>
                  {(marcas ?? []).map((m) => (
                    <option key={m.valor} value={m.valor}>
                      {m.nome}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {fipeLoading && !modelos ? <p className="muted">A carregar FIPE…</p> : null}
            {modelos && modelos.length > 0 ? (
              <div className="data-table-wrap" style={{ marginTop: "1rem" }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Cód. FIPE</th>
                      <th>Modelo</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {modelos.map((row, idx) => (
                      <tr key={`${row.parallelum_model_id ?? row.codigo ?? idx}-${row.modelo}`}>
                        <td className="num">{row.codigo ?? "—"}</td>
                        <td>{row.modelo}</td>
                        <td>
                          {row.parallelum_model_id != null && marcaValor ? (
                            <button
                              type="button"
                              className="btn ghost btn-sm"
                              onClick={() => {
                                void consultarVariantesPorModelo(
                                  Number.parseInt(marcaValor, 10),
                                  row.parallelum_model_id!,
                                );
                              }}
                            >
                              Variantes
                            </button>
                          ) : null}
                          {row.codigo ? (
                            <button
                              type="button"
                              className="btn ghost btn-sm"
                              style={{ marginLeft: "0.35rem" }}
                              onClick={() => {
                                setManualCodigo(row.codigo ?? "");
                                void consultarPreco(row.codigo ?? "");
                              }}
                            >
                              Consultar
                            </button>
                          ) : null}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
            <div className="form-row" style={{ marginTop: "1rem" }}>
              <label>
                Código manual
                <input
                  value={manualCodigo}
                  onChange={(e) => setManualCodigo(e.target.value)}
                  placeholder="ex.: 001004-9"
                />
              </label>
              <button
                type="button"
                className="btn btn-pill"
                onClick={() => void consultarPreco(manualCodigo)}
                disabled={fipeLoading}
              >
                Consultar preço
              </button>
            </div>
            {precoRows && precoRows.length > 0 ? (
              <div className="data-table-wrap" style={{ marginTop: "1rem" }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Variante</th>
                      <th>Ano</th>
                      <th>Valor</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {precoRows.map((row) => (
                      <tr key={`${row.codigoFipe}-${row.anoModelo}-${row.combustivel ?? ""}`}>
                        <td>
                          {row.marca} {row.modelo}
                        </td>
                        <td>{row.anoModelo}</td>
                        <td className="num">{row.valor}</td>
                        <td>
                          <button
                            type="button"
                            className="btn ghost btn-sm"
                            onClick={() => aplicarLinhaPreco(row)}
                          >
                            Aplicar ao formulário
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
          </section>

          {cmv ? (
            <section className="detail-section">
              <h2>CMV estimado</h2>
              <p className="muted">{cmv.nota}</p>
              <div className="kpi-grid">
                <div className="kpi-card">
                  <p className="kpi-label">Compra cadastro</p>
                  <p className="kpi-value">{formatBRL(cmv.purchase_amount_cadastro)}</p>
                </div>
                <div className="kpi-card">
                  <p className="kpi-label">Despesas lanç.</p>
                  <p className="kpi-value">{formatBRL(cmv.total_despesas_lançamentos)}</p>
                </div>
                <div className="kpi-card">
                  <p className="kpi-label">CMV total</p>
                  <p className="kpi-value">{formatBRL(cmv.cmv_total)}</p>
                </div>
              </div>
              {cmv.by_category.length > 0 ? (
                <div className="data-table-wrap" style={{ marginTop: "0.75rem" }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Categoria</th>
                        <th className="num">Total</th>
                      </tr>
                    </thead>
                    <tbody>
                      {cmv.by_category.map((c) => (
                        <tr key={c.slug}>
                          <td>{c.name}</td>
                          <td className="num">{formatBRL(c.total)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
            </section>
          ) : cmvForbidden ? (
            <p className="muted">Resumo CMV disponível com permissão financeira.</p>
          ) : null}

          {minSalePrice ? (
            <section className="detail-section">
              <h2 className="section-title section-title-with-help">
                Preço mínimo sugerido de venda
                <HelpTip label="Como este valor é calculado">
                  <span>
                    <strong>Custo total = CMV + rateio acumulado</strong> de todos os meses em que este veículo
                    participou do rateio da loja.
                    <br />
                    <strong>Break-even</strong> = preço mínimo para não ter prejuízo (= custo total).
                    <br />
                    <strong>Margem mínima do veículo</strong> = configurada na ficha; preço sugerido = custo /
                    (1 - margem%).
                    <br />
                    Se houver referência FIPE, o delta indica quanto espaço existe entre o custo e o mercado.
                  </span>
                </HelpTip>
              </h2>
              <div className="kpi-grid">
                <div className="kpi-card">
                  <p className="kpi-label">Compra (cadastro)</p>
                  <p className="kpi-value">{formatBRL(minSalePrice.purchase_amount_cadastro)}</p>
                </div>
                <div className="kpi-card">
                  <p className="kpi-label">Custos diretos lançados</p>
                  <p className="kpi-value">{formatBRL(minSalePrice.direct_costs_total)}</p>
                </div>
                <div className="kpi-card">
                  <p className="kpi-label">CMV (directo)</p>
                  <p className="kpi-value">{formatBRL(minSalePrice.cmv_total)}</p>
                </div>
                <div className="kpi-card">
                  <p className="kpi-label">Rateio acumulado</p>
                  <p className="kpi-value">{formatBRL(minSalePrice.allocated_total)}</p>
                </div>
                <div className="kpi-card">
                  <p className="kpi-label">Custo total</p>
                  <p className="kpi-value" style={{ fontWeight: 700 }}>
                    {formatBRL(minSalePrice.total_cost)}
                  </p>
                </div>
              </div>
              <div className="kpi-grid" style={{ marginTop: "0.75rem" }}>
                <div className="kpi-card" style={{ border: "2px solid var(--accent)" }}>
                  <p className="kpi-label">Break-even (sem lucro)</p>
                  <p className="kpi-value" style={{ color: "var(--accent)" }}>
                    {formatBRL(minSalePrice.breakeven_price)}
                  </p>
                </div>
                <div className="kpi-card" style={{ border: "2px solid var(--success)" }}>
                  <p className="kpi-label">Mínimo c/ margem ({minSalePrice.margin_percent_used}%)</p>
                  <p className="kpi-value" style={{ color: "var(--success)" }}>
                    {formatBRL(minSalePrice.min_price_5pct_margin)}
                  </p>
                </div>
                {minSalePrice.reference_fipe_price != null ? (
                  <div
                    className="kpi-card"
                    style={{
                      border: `2px solid ${Number(minSalePrice.fipe_vs_cost_delta) >= 0 ? "var(--success)" : "var(--danger)"}`,
                    }}
                  >
                    <p className="kpi-label">
                      FIPE vs custo{" "}
                      <span className="muted" style={{ fontWeight: 400 }}>
                        ({formatBRL(minSalePrice.reference_fipe_price)})
                      </span>
                    </p>
                    <p
                      className="kpi-value"
                      style={{
                        color:
                          Number(minSalePrice.fipe_vs_cost_delta) >= 0 ? "var(--success)" : "var(--danger)",
                      }}
                    >
                      {minSalePrice.fipe_vs_cost_delta != null
                        ? `${Number(minSalePrice.fipe_vs_cost_delta) >= 0 ? "✅ +" : "⚠️ "}${formatBRL(minSalePrice.fipe_vs_cost_delta)}`
                        : "—"}
                    </p>
                    <p className="muted" style={{ fontSize: "0.78rem", marginTop: "0.25rem" }}>
                      {Number(minSalePrice.fipe_vs_cost_delta) >= 0
                        ? "FIPE acima do custo mínimo ✅"
                        : "FIPE abaixo do custo mínimo ⚠️"}
                    </p>
                  </div>
                ) : null}
              </div>
            </section>
          ) : null}

          <section className="detail-section">
            <h2>Histórico de estados</h2>
            {transitions && transitions.length === 0 ? (
              <p className="muted">Sem transições registadas.</p>
            ) : null}
            {transitions && transitions.length > 0 ? (
              <div className="data-table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Quando</th>
                      <th>De</th>
                      <th>Para</th>
                      <th>Motivo</th>
                    </tr>
                  </thead>
                  <tbody>
                    {transitions.map((t) => (
                      <tr key={t.id}>
                        <td>{new Date(t.occurred_at).toLocaleString("pt-BR")}</td>
                        <td>{VEHICLE_STATE_LABEL[t.from_state] ?? t.from_state}</td>
                        <td>{VEHICLE_STATE_LABEL[t.to_state] ?? t.to_state}</td>
                        <td>{t.reason ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
          </section>
        </>
      ) : null}
    </div>
  );
}
