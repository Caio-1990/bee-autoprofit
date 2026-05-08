import { type FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { FinancialEntryEditFullscreen } from "../components/FinancialEntryEditFullscreen";
import { FinancialEntryEditHistory } from "../components/FinancialEntryEditHistory";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import { currentMonthInputValue, formatBRL, monthRangeISO } from "../lib/format";
import type {
  AllocationRunDetail,
  BankAccount,
  CashRegister,
  CashRegisterSummary,
  FinanceReportSummary,
  FinancialEntry,
  FinancialEntryCreateResponse,
  VehicleCostCategory,
} from "../types/finance";
import type { VehicleOut } from "../types/vehicles";

function vehicleOptionLabel(v: VehicleOut): string {
  const plate = v.plate?.trim() || "sem placa";
  return `${plate} · ${v.brand} ${v.model}`;
}

const SITUACAO_LABEL: Record<string, string> = {
  quitado: "Quitado",
  em_aberto: "Em aberto",
  atrasado: "Atrasado",
};

const SERIES_LABEL: Record<string, string> = {
  pontual: "Pontual",
  parcelado: "Parcelado",
  recorrente: "Recorrente",
};

/** `day_share` decimal 0–1 → texto percentual (pt-BR). */
function formatDaySharePercent(dayShare: string): string {
  const n = Number.parseFloat(dayShare);
  if (!Number.isFinite(n)) {
    return "—";
  }
  return `${(n * 100).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 4 })}%`;
}

function parseDecimalInput(s: string): number {
  return Number(s.replace(/\s/g, "").replace(",", "."));
}

function statusOptionsForTipo(tipo: "receita" | "despesa"): { value: string; label: string }[] {
  if (tipo === "receita") {
    return [
      { value: "pendente", label: "Pendente" },
      { value: "recebido", label: "Recebido" },
    ];
  }
  return [
    { value: "pendente", label: "Pendente" },
    { value: "pago", label: "Pago" },
  ];
}

export function FinancePage() {
  const { token } = useAuth();
  const { me } = useAuthMe();
  const [period, setPeriod] = useState(currentMonthInputValue);
  const [mode, setMode] = useState<"caixa" | "competencia">("competencia");
  const [summary, setSummary] = useState<FinanceReportSummary | null>(null);
  const [entries, setEntries] = useState<FinancialEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const range = useMemo(() => monthRangeISO(period), [period]);

  const loadData = useCallback(async () => {
    if (!token) {
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const sq = new URLSearchParams({
        mode,
        date_from: range.from,
        date_to: range.to,
      });
      const eq = new URLSearchParams({
        competence_from: range.from,
        competence_to: range.to,
      });
      const [sum, ent] = await Promise.all([
        apiJson<FinanceReportSummary>(`/finance/reports/summary?${sq}`, { token }),
        apiJson<FinancialEntry[]>(`/finance/entries?${eq}`, { token }),
      ]);
      setSummary(sum);
      setEntries(ent);
    } catch (e) {
      setSummary(null);
      setEntries(null);
      if (e instanceof ApiError && e.status === 403) {
        setError("Sem permissão para o módulo financeiro.");
      } else {
        setError(e instanceof ApiError ? e.message : "Erro ao carregar dados.");
      }
    } finally {
      setLoading(false);
    }
  }, [token, mode, range.from, range.to]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const [vehicles, setVehicles] = useState<VehicleOut[] | null>(null);
  const [vehiclesNote, setVehiclesNote] = useState<string | null>(null);
  const [costCategories, setCostCategories] = useState<VehicleCostCategory[] | null>(null);
  const [bankAccounts, setBankAccounts] = useState<BankAccount[] | null>(null);
  const [openRegisters, setOpenRegisters] = useState<CashRegister[] | null>(null);
  const [registerSummary, setRegisterSummary] = useState<CashRegisterSummary | null>(null);
  const [cashOpsError, setCashOpsError] = useState<string | null>(null);
  const [openingByBank, setOpeningByBank] = useState<Record<string, string>>({});
  const [closingByRegister, setClosingByRegister] = useState<Record<string, string>>({});
  const [submittingOpenBankId, setSubmittingOpenBankId] = useState<string | null>(null);
  const [submittingCloseRegisterId, setSubmittingCloseRegisterId] = useState<string | null>(null);
  const [entryCashRegisterId, setEntryCashRegisterId] = useState("");

  const loadVehiclesAndCategories = useCallback(async () => {
    if (!token) {
      return;
    }
    setVehiclesNote(null);
    let vlist: VehicleOut[] = [];
    let cats: VehicleCostCategory[] = [];
    const notes: string[] = [];

    try {
      vlist = await apiJson<VehicleOut[]>("/vehicles", { token });
    } catch (e) {
      vlist = [];
      if (e instanceof ApiError && e.status === 403) {
        notes.push("Sem permissão para listar veículos — associação por placa indisponível para este utilizador.");
      } else {
        notes.push(e instanceof ApiError ? e.message : "Erro ao carregar veículos.");
      }
    }

    try {
      cats = await apiJson<VehicleCostCategory[]>("/finance/vehicle-cost-categories", { token });
    } catch (e) {
      cats = [];
      if (e instanceof ApiError && e.status === 403) {
        notes.push("Sem permissão para categorias de custo CMV.");
      } else if (e instanceof ApiError && e.status === 503) {
        notes.push(
          "Serviço temporariamente indisponível. Confirme se a aplicação está a correr e tente de novo dentro de instantes.",
        );
      } else {
        notes.push(e instanceof ApiError ? e.message : "Erro ao carregar categorias de custo.");
      }
    }

    setVehicles(vlist);
    setCostCategories(cats.filter((c) => c.is_active));
    setVehiclesNote(notes.length ? notes.join(" ") : null);
  }, [token]);

  const loadCashRegistersData = useCallback(async () => {
    if (!token) {
      return;
    }
    try {
      const [banks, opens, summary] = await Promise.all([
        apiJson<BankAccount[]>("/finance/bank-accounts", { token }),
        apiJson<CashRegister[]>("/finance/cash-registers?status=aberto", { token }),
        apiJson<CashRegisterSummary>("/finance/cash-registers/summary", { token }),
      ]);
      setBankAccounts(banks);
      setOpenRegisters(opens);
      setRegisterSummary(summary);
    } catch (e) {
      setBankAccounts([]);
      setOpenRegisters([]);
      setRegisterSummary(null);
      setCashOpsError(e instanceof ApiError ? e.message : "Falha ao carregar caixas por banco.");
    }
  }, [token]);

  useEffect(() => {
    void loadVehiclesAndCategories();
  }, [loadVehiclesAndCategories]);

  useEffect(() => {
    void loadCashRegistersData();
  }, [loadCashRegistersData]);

  const vehicleLabelById = useMemo(() => {
    const m = new Map<string, string>();
    for (const v of vehicles ?? []) {
      m.set(v.id, vehicleOptionLabel(v));
    }
    return m;
  }, [vehicles]);

  const [vehicleFilter, setVehicleFilter] = useState("");
  const [entryVehicleId, setEntryVehicleId] = useState("");
  const [entryCostCategoryId, setEntryCostCategoryId] = useState("");

  const filteredVehicles = useMemo(() => {
    const list = vehicles ?? [];
    const q = vehicleFilter.trim().toLowerCase();
    if (!q) {
      return list;
    }
    return list.filter((v) => {
      const hay = `${v.plate ?? ""} ${v.brand} ${v.model}`.toLowerCase();
      return hay.includes(q);
    });
  }, [vehicles, vehicleFilter]);

  const [tipo, setTipo] = useState<"receita" | "despesa">("despesa");
  const [status, setStatus] = useState("pendente");
  const [dataCompetencia, setDataCompetencia] = useState(range.from);
  const [dataPagamento, setDataPagamento] = useState("");
  const [amount, setAmount] = useState("");
  const [category, setCategory] = useState("");
  const [description, setDescription] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [formOk, setFormOk] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [scheduleMode, setScheduleMode] = useState<"pontual" | "parcelado" | "recorrente">("pontual");
  const [installmentTotal, setInstallmentTotal] = useState("");
  const [excludeFromShopAllocation, setExcludeFromShopAllocation] = useState(false);

  const { allocYear, allocMonth } = useMemo(() => {
    const p = period.split("-");
    return { allocYear: Number(p[0]), allocMonth: Number(p[1]) };
  }, [period]);

  const [allocation, setAllocation] = useState<AllocationRunDetail | null>(null);
  const [allocationLoading, setAllocationLoading] = useState(true);
  const [allocationErr, setAllocationErr] = useState<string | null>(null);
  const [allocationNotFound, setAllocationNotFound] = useState(false);
  const [runAllocSubmitting, setRunAllocSubmitting] = useState(false);
  const [togglingShopAllocId, setTogglingShopAllocId] = useState<string | null>(null);
  const [entriesActionErr, setEntriesActionErr] = useState<string | null>(null);
  const [editingEntry, setEditingEntry] = useState<FinancialEntry | null>(null);

  const loadAllocation = useCallback(async () => {
    if (!token) {
      return;
    }
    if (!Number.isFinite(allocYear) || !Number.isFinite(allocMonth)) {
      return;
    }
    setAllocationLoading(true);
    setAllocationErr(null);
    setAllocationNotFound(false);
    try {
      const d = await apiJson<AllocationRunDetail | null>(
        `/finance/allocations/${allocYear}/${allocMonth}`,
        {
          token,
        },
      );
      if (d == null) {
        setAllocation(null);
        setAllocationNotFound(true);
        return;
      }
      setAllocation(d);
    } catch (e) {
      setAllocation(null);
      if (e instanceof ApiError && e.status === 404) {
        setAllocationNotFound(true);
      } else {
        setAllocationErr(
          e instanceof ApiError
            ? e.message
            : e instanceof Error
              ? e.message
              : "Erro ao carregar rateio.",
        );
      }
    } finally {
      setAllocationLoading(false);
    }
  }, [token, allocYear, allocMonth]);

  useEffect(() => {
    void loadAllocation();
  }, [loadAllocation]);

  useEffect(() => {
    setEntriesActionErr(null);
  }, [period]);

  useEffect(() => {
    setDataCompetencia(range.from);
  }, [range.from]);

  useEffect(() => {
    const allowed = statusOptionsForTipo(tipo).map((o) => o.value);
    if (!allowed.includes(status)) {
      setStatus("pendente");
    }
  }, [tipo, status]);

  useEffect(() => {
    if (tipo === "receita") {
      setEntryCostCategoryId("");
    }
  }, [tipo]);

  useEffect(() => {
    if ((tipo === "receita" || tipo === "despesa") && !entryCashRegisterId) {
      const first = (openRegisters ?? [])[0];
      if (first) {
        setEntryCashRegisterId(first.id);
      }
    }
  }, [tipo, entryCashRegisterId, openRegisters]);

  useEffect(() => {
    if (scheduleMode === "pontual") {
      setInstallmentTotal("");
    }
  }, [scheduleMode]);

  async function onCreateEntry(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    setFormOk(null);
    if (!token) {
      return;
    }
    const settled = status === "pago" || status === "recebido";
    if (settled && !dataPagamento.trim()) {
      setFormError("Lançamentos quitados exigem data de pagamento.");
      return;
    }
    const amt = Number(amount.replace(",", "."));
    if (!Number.isFinite(amt) || amt <= 0) {
      setFormError("Indique um montante válido (> 0).");
      return;
    }
    const vid = entryVehicleId.trim() || null;
    if (tipo === "despesa" && vid && !entryCostCategoryId.trim()) {
      setFormError(
        "Despesa associada a um veículo exige categoria de custo (CMV), ex.: compra, preparação — para o total ir para o CMV do veículo.",
      );
      return;
    }
    if ((tipo === "receita" || tipo === "despesa") && !entryCashRegisterId.trim()) {
      setFormError("Selecione um caixa aberto para vincular o lançamento.");
      return;
    }
    if (scheduleMode === "parcelado") {
      const n = Number.parseInt(installmentTotal.trim(), 10);
      if (!Number.isFinite(n) || n < 2 || n > 120) {
        setFormError("Parcelamento: indique o número de parcelas (entre 2 e 120).");
        return;
      }
    }
    if (scheduleMode === "recorrente" && installmentTotal.trim() !== "") {
      const n = Number.parseInt(installmentTotal.trim(), 10);
      if (!Number.isFinite(n) || n < 2 || n > 120) {
        setFormError("Plano mensal (recorrente): indique entre 2 e 120 meses, ou deixe em branco para um único registo.");
        return;
      }
    }
    setSubmitting(true);
    try {
      const body: Record<string, unknown> = {
        data_competencia: dataCompetencia,
        amount: String(amt),
        tipo,
        status,
        vehicle_id: vid,
        vehicle_cost_category_id:
          tipo === "despesa" && vid ? entryCostCategoryId.trim() || null : null,
        category: category.trim() || null,
        description: description.trim() || null,
        schedule_mode: scheduleMode,
        exclude_from_shop_allocation: excludeFromShopAllocation,
        cash_register_id: entryCashRegisterId.trim() || null,
      };
      if (scheduleMode === "parcelado") {
        body.installment_total = Number.parseInt(installmentTotal.trim(), 10);
      } else if (scheduleMode === "recorrente" && installmentTotal.trim() !== "") {
        body.installment_total = Number.parseInt(installmentTotal.trim(), 10);
      }
      if (settled) {
        body.data_pagamento = dataPagamento.trim();
      } else {
        body.data_pagamento = null;
      }
      const res = await apiJson<FinancialEntryCreateResponse>("/finance/entries", {
        method: "POST",
        token,
        body: JSON.stringify(body),
      });
      setFormOk(
        res.entries.length > 1
          ? `Criadas ${res.entries.length} linhas (competência mensal a partir da data; 1.ª com o estado que escolheu, demais em aberto).`
          : scheduleMode === "recorrente"
            ? "Lançamento recorrente registado (conta fixa sem plano de meses)."
            : "Lançamento criado.",
      );
      setAmount("");
      setCategory("");
      setDescription("");
      setDataPagamento("");
      setStatus("pendente");
      setEntryVehicleId("");
      setEntryCostCategoryId("");
      setVehicleFilter("");
      setScheduleMode("pontual");
      setInstallmentTotal("");
      setExcludeFromShopAllocation(false);
      setEntryCashRegisterId("");
      await loadData();
      void loadAllocation();
      await loadCashRegistersData();
    } catch (err) {
      if (err instanceof ApiError && err.status === 403) {
        setFormError("Sem permissão para criar lançamentos.");
      } else {
        setFormError(err instanceof ApiError ? err.message : "Falha ao criar.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function onOpenRegister(bankAccountId: string) {
    if (!token) {
      return;
    }
    setCashOpsError(null);
    const val = openingByBank[bankAccountId] ?? "0";
    const opening = parseDecimalInput(val);
    if (!Number.isFinite(opening) || opening < 0) {
      setCashOpsError("Saldo de abertura inválido.");
      return;
    }
    setSubmittingOpenBankId(bankAccountId);
    try {
      await apiJson<CashRegister>("/finance/cash-registers/open", {
        method: "POST",
        token,
        body: JSON.stringify({
          bank_account_id: bankAccountId,
          opening_balance: String(opening),
          notes: null,
        }),
      });
      await loadCashRegistersData();
    } catch (e) {
      setCashOpsError(e instanceof ApiError ? e.message : "Falha ao abrir caixa.");
    } finally {
      setSubmittingOpenBankId(null);
    }
  }

  async function onCloseRegister(registerId: string) {
    if (!token) {
      return;
    }
    setCashOpsError(null);
    const val = closingByRegister[registerId] ?? "";
    const closing = parseDecimalInput(val);
    if (!Number.isFinite(closing)) {
      setCashOpsError("Informe o saldo final para fechar o caixa.");
      return;
    }
    setSubmittingCloseRegisterId(registerId);
    try {
      await apiJson<CashRegister>(`/finance/cash-registers/${registerId}/close`, {
        method: "POST",
        token,
        body: JSON.stringify({
          closing_balance: String(closing),
          notes: null,
        }),
      });
      await loadCashRegistersData();
    } catch (e) {
      setCashOpsError(e instanceof ApiError ? e.message : "Falha ao fechar caixa.");
    } finally {
      setSubmittingCloseRegisterId(null);
    }
  }

  const openRegisterByBank = useMemo(() => {
    const map = new Map<string, CashRegister>();
    for (const row of openRegisters ?? []) {
      map.set(row.bank_account_id, row);
    }
    return map;
  }, [openRegisters]);

  const bankLabel = useCallback(
    (bank: BankAccount) => {
      const codePrefix = bank.bank_code ? `${bank.bank_code} - ` : "";
      return `${codePrefix}${bank.bank_name} (${bank.nickname})`;
    },
    [],
  );

  async function onRunAllocation() {
    if (!token) {
      return;
    }
    if (
      allocation &&
      !window.confirm(
        "Reexecutar o rateio substitui a distribuição actual deste mês pelos veículos. Continuar?",
      )
    ) {
      return;
    }
    setRunAllocSubmitting(true);
    setAllocationErr(null);
    try {
      const d = await apiJson<AllocationRunDetail>("/finance/allocations/run", {
        method: "POST",
        token,
        body: JSON.stringify({ calendar_year: allocYear, calendar_month: allocMonth }),
      });
      setAllocation(d);
      setAllocationNotFound(false);
    } catch (e) {
      if (e instanceof ApiError) {
        setAllocationErr(e.message);
      } else {
        setAllocationErr("Falha ao executar o rateio.");
      }
    } finally {
      setRunAllocSubmitting(false);
    }
  }

  async function onToggleEntryShopAllocation(row: FinancialEntry) {
    if (!token || row.tipo !== "despesa" || row.vehicle_id) {
      return;
    }
    setTogglingShopAllocId(row.id);
    setEntriesActionErr(null);
    try {
      await apiJson<FinancialEntry>(`/finance/entries/${row.id}`, {
        method: "PATCH",
        token,
        body: JSON.stringify({
          exclude_from_shop_allocation: !row.exclude_from_shop_allocation,
        }),
      });
      await loadData();
      void loadAllocation();
    } catch (e) {
      if (e instanceof ApiError) {
        setEntriesActionErr(e.message);
      } else {
        setEntriesActionErr("Falha ao actualizar a opção de rateio do lançamento.");
      }
    } finally {
      setTogglingShopAllocId(null);
    }
  }

  const canEditEntries = !!me?.capabilities?.includes("financial.entries.edit");

  return (
    <div className="page">
      <h1>Financeiro</h1>
      <p className="muted dashboard-intro">
        <span>Resumo do mês e tabela de lançamentos por competência.</span>
        <HelpTip label="Modo do resumo e tabela">
          <span>
            O modo do resumo (caixa ou competência) altera o relatório agregado no topo. A tabela de lançamentos abaixo
            continua a listar movimentos cuja data de competência cai no mês seleccionado.
          </span>
        </HelpTip>
      </p>
      <div className="toolbar">
        <label>
          Mês{" "}
          <input type="month" value={period} onChange={(e) => setPeriod(e.target.value)} />
        </label>
        <label>
          Modo resumo{" "}
          <select value={mode} onChange={(e) => setMode(e.target.value as "caixa" | "competencia")}>
            <option value="competencia">Competência</option>
            <option value="caixa">Caixa</option>
          </select>
        </label>
      </div>

      <section className="detail-section" style={{ marginTop: "1rem" }} aria-label="Caixas por banco">
        <h2 className="section-title section-title-with-help">
          Múltiplos caixas por banco
          <HelpTip label="Como operar os caixas">
            <span>
              Cada conta bancária pode manter um caixa aberto simultaneamente. Ao fechar, informe o saldo físico
              declarado para registrar a discrepância.
            </span>
          </HelpTip>
        </h2>
        <p className="muted" style={{ marginTop: 0 }}>
          Configure contas em <Link to="/settings/bank-accounts">Configurações → Contas bancárias</Link>.
        </p>
        {registerSummary ? (
          <div className="kpi-grid" style={{ marginTop: "0.75rem" }}>
            <div className="kpi-card">
              <p className="kpi-label">Caixas abertos</p>
              <p className="kpi-value">{registerSummary.open_registers}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Total abertura</p>
              <p className="kpi-value">{formatBRL(registerSummary.total_opening_balance)}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Saldo calculado total</p>
              <p className="kpi-value">{formatBRL(registerSummary.total_calculated_balance)}</p>
            </div>
          </div>
        ) : null}
        {cashOpsError ? <p className="error">{cashOpsError}</p> : null}
        {bankAccounts && bankAccounts.length > 0 ? (
          <div className="cash-register-grid" style={{ marginTop: "0.9rem" }}>
            {bankAccounts.map((bank) => {
              const open = openRegisterByBank.get(bank.id);
              return (
                <article key={bank.id} className="cash-register-card">
                  <header className="cash-register-card__head">
                    <h3 className="cash-register-card__title">{bankLabel(bank)}</h3>
                    <span className={`status-badge ${open ? "status-badge--pending" : "status-badge--paid"}`}>
                      {open ? "Aberto" : "Fechado"}
                    </span>
                  </header>

                  {open ? (
                    <>
                      <p className="cash-register-card__meta">
                        Aberto em <strong>{new Date(open.opened_at).toLocaleString("pt-BR")}</strong>
                      </p>
                      <div className="cash-register-card__stats">
                        <p>
                          <span>Saldo inicial</span>
                          <strong>{formatBRL(open.opening_balance)}</strong>
                        </p>
                      </div>
                      <label className="cash-register-card__field">
                        Saldo final declarado
                        <input
                          value={closingByRegister[open.id] ?? ""}
                          onChange={(e) =>
                            setClosingByRegister((prev) => ({ ...prev, [open.id]: e.target.value }))
                          }
                          inputMode="decimal"
                          placeholder="0,00"
                        />
                      </label>
                      <div className="cash-register-card__actions">
                        <button
                          type="button"
                          className="btn primary btn-pill"
                          disabled={submittingCloseRegisterId === open.id}
                          onClick={() => void onCloseRegister(open.id)}
                        >
                          {submittingCloseRegisterId === open.id ? "A fechar…" : "Fechar caixa"}
                        </button>
                      </div>
                    </>
                  ) : (
                    <>
                      <p className="cash-register-card__meta">Sem caixa aberto para esta conta.</p>
                      <label className="cash-register-card__field">
                        Saldo inicial
                        <input
                          value={openingByBank[bank.id] ?? "0"}
                          onChange={(e) =>
                            setOpeningByBank((prev) => ({ ...prev, [bank.id]: e.target.value }))
                          }
                          inputMode="decimal"
                          placeholder="0,00"
                        />
                      </label>
                      <div className="cash-register-card__actions">
                        <button
                          type="button"
                          className="btn primary btn-pill"
                          disabled={submittingOpenBankId === bank.id}
                          onClick={() => void onOpenRegister(bank.id)}
                        >
                          {submittingOpenBankId === bank.id ? "A abrir…" : "Abrir caixa"}
                        </button>
                      </div>
                    </>
                  )}
                </article>
              );
            })}
          </div>
        ) : null}
        {bankAccounts && bankAccounts.length === 0 ? (
          <p className="muted">
            Nenhuma conta bancária ativa cadastrada. Cadastre em{" "}
            <Link to="/settings/bank-accounts">Contas bancárias</Link>.
          </p>
        ) : null}
      </section>

      {loading ? <p>A carregar…</p> : null}
      {error ? <p className="error">{error}</p> : null}

      {summary && !error ? (
        <>
          <h2 className="section-title">Resumo ({summary.mode})</h2>
          <p className="muted" style={{ marginTop: 0, fontSize: "0.85rem" }}>
            {summary.mode_label}
          </p>
          <div className="kpi-grid">
            <div className="kpi-card">
              <p className="kpi-label">Receitas</p>
              <p className="kpi-value">{formatBRL(summary.total_receitas)}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Despesas</p>
              <p className="kpi-value">{formatBRL(summary.total_despesas)}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Saldo</p>
              <p className="kpi-value">{formatBRL(summary.saldo)}</p>
            </div>
            <div className="kpi-card">
              <p className="kpi-label">Lançamentos</p>
              <p className="kpi-value">{summary.lançamentos_considerados}</p>
            </div>
          </div>
        </>
      ) : null}

      <h2 className="section-title">Lançamentos (competência no mês)</h2>
      {entriesActionErr ? <p className="error">{entriesActionErr}</p> : null}
      {entries && entries.length === 0 ? <p className="muted">Sem lançamentos neste período.</p> : null}
      {entries && entries.length > 0 ? (
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Competência</th>
                <th>Pagamento</th>
                <th>Tipo</th>
                <th>Estado</th>
                <th>Situação</th>
                <th>Série</th>
                <th className="num">Montante</th>
                <th>Veículo</th>
                <th>Categoria</th>
                <th>Descrição</th>
                <th>Rateio loja</th>
                <th>Ações</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((row) => (
                <tr key={row.id}>
                  <td>{row.data_competencia}</td>
                  <td>{row.data_pagamento ?? "—"}</td>
                  <td>{row.tipo}</td>
                  <td>{row.status}</td>
                  <td>{SITUACAO_LABEL[row.situacao] ?? row.situacao}</td>
                  <td>
                    {SERIES_LABEL[row.series_kind] ?? row.series_kind}
                    {(row.series_kind === "parcelado" || row.series_kind === "recorrente") &&
                    row.installment_index != null &&
                    row.installment_total != null
                      ? ` · ${row.installment_index}/${row.installment_total}`
                      : ""}
                  </td>
                  <td className="num">{formatBRL(row.amount)}</td>
                  <td>
                    {row.vehicle_id
                      ? (vehicleLabelById.get(row.vehicle_id) ??
                        `${row.vehicle_id.slice(0, 8)}…`)
                      : "—"}
                  </td>
                  <td>{row.category ?? row.cost_category_name ?? "—"}</td>
                  <td>{row.description ?? "—"}</td>
                  <td>
                    {row.tipo === "despesa" && !row.vehicle_id ? (
                      <label
                        className="toggle-wrap"
                        title="Incluir o montante no total a repartir pelo rateio mensal"
                      >
                        <input
                          type="checkbox"
                          checked={!row.exclude_from_shop_allocation}
                          onChange={() => {
                            void onToggleEntryShopAllocation(row);
                          }}
                          disabled={togglingShopAllocId === row.id}
                        />
                        <span className="toggle-track" />
                        <span className="muted" style={{ fontSize: "0.85rem" }}>
                          {row.exclude_from_shop_allocation ? "Excluído" : "Incluído"}
                        </span>
                      </label>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td>
                    {canEditEntries ? (
                      <button
                        type="button"
                        className="btn btn-pill"
                        onClick={() => setEditingEntry(row)}
                      >
                        Editar
                      </button>
                    ) : (
                      "—"
                    )}
                    <FinancialEntryEditHistory token={token ?? ""} entryId={row.id} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {token && editingEntry ? (
        <FinancialEntryEditFullscreen
          token={token}
          entry={editingEntry}
          vehicles={vehicles ?? []}
          costCategories={costCategories ?? []}
          onClose={() => setEditingEntry(null)}
          onSaved={loadData}
        />
      ) : null}

      <section style={{ marginTop: "1.75rem" }}>
        <h2 className="section-title section-title-with-help">
          Rateio mensal (custos da loja)
          <HelpTip label="Como o rateio mensal funciona">
            <span>
              Soma as <strong>despesas sem veículo</strong> com competência em{" "}
              {String(allocMonth).padStart(2, "0")}/{allocYear} (excepto as marcadas «excluído» na tabela) e reparte pelos
              veículos em <em>em preparação</em> ou <em>disponível</em>, proporcionalmente aos <strong>dias em stock</strong>{" "}
              nesse mês. Voltar a executar <strong>substitui</strong> a última execução deste período — faça-o se
              alterou lançamentos.
            </span>
          </HelpTip>
        </h2>
        {allocationLoading ? <p className="muted">A carregar rateio…</p> : null}
        {allocationErr ? <p className="error">{allocationErr}</p> : null}
        {!allocationLoading && !allocationErr && allocationNotFound && !allocation ? (
          <p className="muted">Ainda não há rateio executado para este mês.</p>
        ) : null}
        <div style={{ marginTop: "0.75rem" }}>
          <button
            type="button"
            className="btn primary btn-pill"
            onClick={() => {
              void onRunAllocation();
            }}
            disabled={runAllocSubmitting}
          >
            {runAllocSubmitting
              ? "A processar…"
              : allocation
                ? "Reexecutar rateio do mês"
                : "Executar rateio do mês"}
          </button>
        </div>
        {allocation && !allocationErr ? (
          <>
            <div className="kpi-grid" style={{ marginTop: "1rem" }}>
              <div className="kpi-card">
                <p className="kpi-label">Custos da loja (mês)</p>
                <p className="kpi-value">{formatBRL(allocation.total_shop_costs)}</p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Dias veículo (soma)</p>
                <p className="kpi-value">{String(allocation.total_eligible_vehicle_days)}</p>
              </div>
              <div className="kpi-card">
                <p className="kpi-label">Última execução</p>
                <p className="kpi-value" style={{ fontSize: "0.95rem" }}>
                  {new Date(allocation.created_at).toLocaleString("pt-BR")}
                </p>
              </div>
            </div>
            {allocation.lines.length === 0 ? (
              <p className="muted" style={{ marginTop: "0.75rem" }}>
                Sem veículos com dias elegíveis ou total de custos a repartir é zero — não há linhas.
              </p>
            ) : (
              <div className="data-table-wrap" style={{ marginTop: "0.75rem" }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Veículo</th>
                      <th className="num">Dias elegíveis</th>
                      <th className="num">Parte do mês</th>
                      <th className="num">Valor alocado</th>
                    </tr>
                  </thead>
                  <tbody>
                    {allocation.lines.map((ln) => {
                      const name = [ln.brand, ln.model].filter(Boolean).join(" ").trim() || "—";
                      const plate = ln.plate?.trim() || "sem placa";
                      return (
                        <tr key={ln.vehicle_id}>
                          <td>
                            <Link to={`/vehicles/${ln.vehicle_id}`}>{plate}</Link>
                            <span className="muted"> · {name}</span>
                          </td>
                          <td className="num">{ln.eligible_days}</td>
                          <td className="num">{formatDaySharePercent(ln.day_share)}</td>
                          <td className="num">{formatBRL(ln.allocated_amount)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
            {allocation.nota ? (
              <p className="dashboard-foot muted" style={{ marginTop: "0.75rem", fontSize: "0.82rem" }}>
                <span>Nota da última execução</span>
                <HelpTip label="Texto completo da nota">{allocation.nota}</HelpTip>
              </p>
            ) : null}
          </>
        ) : null}
      </section>

      {!error ? (
        <form className="finance-form" onSubmit={onCreateEntry}>
          <h2 className="section-title section-title-with-help" style={{ marginTop: 0 }}>
            Novo lançamento
            <HelpTip label="Regras e opções do formulário">
              <span>
                Requer permissão de escrita no financeiro. Receita: pendente ou recebida. Despesa: pendente ou paga.
                Lançamentos quitados exigem data de pagamento. Pode associar o lançamento a um veículo: despesas com
                veículo entram no custo do veículo (CMV) e pedem categoria. <strong>Parcelado</strong> e{" "}
                <strong>recorrente com N meses</strong> criam N linhas na mesma data do mês; pode marcar a primeira como
                paga ou recebida com data de pagamento; as seguintes ficam pendentes («em aberto» ou «atrasado» após a
                competência). <strong>Recorrente</strong> sem número de meses gera um único registo (conta fixa). Despesa
                sem veículo entra no <strong>rateio mensal da loja</strong> por defeito; use «Fora do rateio» para não
                repartir entre veículos.
              </span>
            </HelpTip>
          </h2>
          {vehiclesNote ? <p className="muted">{vehiclesNote}</p> : null}
          {formError ? <p className="error">{formError}</p> : null}
          {formOk ? <p className="muted">{formOk}</p> : null}
          <div className="form-row">
            <label>
              Competência
              <input
                type="date"
                value={dataCompetencia}
                onChange={(e) => setDataCompetencia(e.target.value)}
                required
              />
            </label>
            <label>
              Tipo
              <select value={tipo} onChange={(e) => setTipo(e.target.value as "receita" | "despesa")}>
                <option value="despesa">Despesa</option>
                <option value="receita">Receita</option>
              </select>
            </label>
            <label>
              Estado
              <select value={status} onChange={(e) => setStatus(e.target.value)}>
                {statusOptionsForTipo(tipo).map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Pagamento {(status === "pago" || status === "recebido") ? "(obrig.)" : "(opc.)"}
              <input
                type="date"
                value={dataPagamento}
                onChange={(e) => setDataPagamento(e.target.value)}
                disabled={status === "pendente"}
              />
            </label>
            <label>
              Montante (R$)
              <input
                type="text"
                inputMode="decimal"
                placeholder="0,00"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                required
              />
            </label>
            <label>
              Categoria livre (opc.)
              <input value={category} onChange={(e) => setCategory(e.target.value)} maxLength={120} />
            </label>
            <label>
              Caixa (obrig. para receita/despesa)
              <select
                value={entryCashRegisterId}
                onChange={(e) => setEntryCashRegisterId(e.target.value)}
                required={tipo === "receita" || tipo === "despesa"}
              >
                <option value="">— Selecione caixa aberto —</option>
                {(openRegisters ?? []).map((r) => {
                  const bank = (bankAccounts ?? []).find((b) => b.id === r.bank_account_id);
                  const label = bank ? `${bank.nickname} (${bank.bank_name})` : r.bank_account_id;
                  return (
                    <option key={r.id} value={r.id}>
                      {label}
                    </option>
                  );
                })}
              </select>
            </label>
          </div>
          <div className="form-row" style={{ marginTop: "0.75rem", flexWrap: "wrap" }}>
            <label>
              Tipo de lançamento
              <select
                value={scheduleMode}
                onChange={(e) =>
                  setScheduleMode(e.target.value as "pontual" | "parcelado" | "recorrente")
                }
              >
                <option value="pontual">Pontual (uma vez)</option>
                <option value="parcelado">Parcelado (N parcelas, mesma data do mês)</option>
                <option value="recorrente">Recorrente (conta fixa ou contrato em N meses)</option>
              </select>
            </label>
            {scheduleMode === "parcelado" || scheduleMode === "recorrente" ? (
              <label>
                {scheduleMode === "parcelado" ? "Nº de parcelas" : "Meses no contrato (opc.)"}
                <input
                  value={installmentTotal}
                  onChange={(e) => setInstallmentTotal(e.target.value)}
                  placeholder={scheduleMode === "parcelado" ? "ex.: 12" : "vazio = 1 registo; ex.: 8"}
                  inputMode="numeric"
                  min={2}
                  max={120}
                />
              </label>
            ) : null}
          </div>
          {tipo === "despesa" && !entryVehicleId ? (
            <div className="form-row" style={{ marginTop: "0.5rem" }}>
              <label className="toggle-wrap">
                <input
                  type="checkbox"
                  checked={excludeFromShopAllocation}
                  onChange={(e) => setExcludeFromShopAllocation(e.target.checked)}
                />
                <span className="toggle-track" />
                <span>Fora do rateio mensal da loja (não repartir este custo pelos veículos)</span>
              </label>
            </div>
          ) : null}
          <div className="form-row" style={{ marginTop: "0.75rem", flexWrap: "wrap" }}>
            <label style={{ flex: "1 1 14rem", minWidth: "12rem" }}>
              Filtrar veículo (placa, marca…)
              <input
                value={vehicleFilter}
                onChange={(e) => setVehicleFilter(e.target.value)}
                placeholder="ex.: ABC1D23 ou Civic"
                disabled={!vehicles || vehicles.length === 0}
              />
            </label>
            <label style={{ flex: "2 1 18rem", minWidth: "14rem" }}>
              Veículo (opcional — «centro de custo»)
              <select
                value={entryVehicleId}
                onChange={(e) => {
                  setEntryVehicleId(e.target.value);
                  if (!e.target.value) {
                    setEntryCostCategoryId("");
                  }
                }}
                disabled={!vehicles || vehicles.length === 0}
              >
                <option value="">— Não associar —</option>
                {filteredVehicles.map((v) => (
                  <option key={v.id} value={v.id}>
                    {vehicleOptionLabel(v)}
                  </option>
                ))}
              </select>
            </label>
            {tipo === "despesa" && entryVehicleId ? (
              <label style={{ flex: "1 1 14rem", minWidth: "12rem" }}>
                Categoria CMV (obrig. com veículo)
                <select
                  value={entryCostCategoryId}
                  onChange={(e) => setEntryCostCategoryId(e.target.value)}
                  required
                >
                  <option value="">— Escolher —</option>
                  {(costCategories ?? []).map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
          </div>
          <div className="form-row" style={{ marginTop: "0.75rem" }}>
            <label style={{ flex: 1, minWidth: "12rem" }}>
              Descrição (opc.)
              <input value={description} onChange={(e) => setDescription(e.target.value)} />
            </label>
            <button
              type="submit"
              className="btn primary btn-pill"
              disabled={submitting || !!error}
            >
              {submitting ? "A guardar…" : "Registar"}
            </button>
          </div>
        </form>
      ) : null}
    </div>
  );
}
