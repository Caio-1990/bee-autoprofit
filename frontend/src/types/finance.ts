/** Alinhado a `FinanceReportSummaryOut` / `FinancialEntryOut` da API. */

export type FinanceReportSummary = {
  mode: string;
  mode_label: string;
  date_from: string;
  date_to: string;
  total_receitas: string;
  total_despesas: string;
  saldo: string;
  /** Nome do campo igual ao da API (PT). */
  lançamentos_considerados: number;
};

export type FinancialEntry = {
  id: string;
  tenant_id: string;
  data_competencia: string;
  data_pagamento: string | null;
  amount: string;
  tipo: string;
  status: string;
  vehicle_id: string | null;
  vehicle_cost_category_id: string | null;
  cost_category_slug: string | null;
  cost_category_name: string | null;
  category: string | null;
  description: string | null;
  sale_id: string | null;
  counterpart_entry_id?: string | null;
  series_kind: string;
  parent_entry_id: string | null;
  installment_index: number | null;
  installment_total: number | null;
  exclude_from_shop_allocation?: boolean;
  situacao: string;
};

export type FinancialEntryCreateResponse = {
  entries: FinancialEntry[];
};

export type VehicleCostCategory = {
  id: string;
  tenant_id: string;
  slug: string;
  name: string;
  sort_order: number;
  is_active: boolean;
};

export type CashDayMovement = {
  total_entradas: string;
  total_saidas: string;
  saldo_movimento: string;
  num_lancamentos: number;
};

export type DailyCashSession = {
  id: string;
  tenant_id: string;
  business_date: string;
  opening_balance: string;
  closing_balance: string | null;
  status: string;
  notes_open: string | null;
  notes_close: string | null;
  opened_at: string;
  opened_by_user_id: string | null;
  closed_at: string | null;
  closed_by_user_id: string | null;
};

export type CashDayDetail = {
  session: DailyCashSession | null;
  movement: CashDayMovement;
  saldo_esperado_fecho: string;
  diferenca_conferencia: string | null;
};

/** `AllocationRunDetailOut` — rateio mensal (épico G). */
export type AllocationLine = {
  vehicle_id: string;
  brand: string | null;
  model: string | null;
  plate: string | null;
  eligible_days: number;
  day_share: string;
  allocated_amount: string;
};

export type AllocationRunDetail = {
  id: string;
  tenant_id: string;
  calendar_year: number;
  calendar_month: number;
  total_shop_costs: string;
  total_eligible_vehicle_days: number;
  created_at: string;
  created_by_user_id: string | null;
  lines: AllocationLine[];
  nota: string;
};
