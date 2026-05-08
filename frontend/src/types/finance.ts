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
  cash_register_id?: string | null;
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

export type FinancialEntryEditPayload = {
  description?: string | null;
  amount?: string | null;
  category_id?: string | null;
  transaction_date?: string | null;
  notes?: string | null;
  reason: string;
};

export type FinancialEntryEditHistoryItem = {
  id: string;
  financial_entry_id: string;
  edited_by_user_id: string | null;
  edited_by_user_name: string | null;
  edited_at: string;
  changes_json: Record<string, { old: string | null; new: string | null }>;
  reason: string;
};

export type FinancialEntrySeriesItem = {
  id: string;
  installment_index: number | null;
  installment_total: number | null;
  data_competencia: string;
  data_pagamento: string | null;
  amount: string;
  status: string;
  can_delete: boolean;
};

export type DeleteFinancialEntryRequest = {
  id: string;
  reason: string;
};

export type FinancialEntrySeriesEditPayload = {
  description?: string | null;
  amount?: string | null;
  category_id?: string | null;
  vehicle_id?: string | null;
  transaction_date?: string | null;
  installment_total?: number | null;
  series_kind?: "parcelado" | "recorrente" | null;
  reason: string;
};

export type FinancialEntrySeriesPreview = {
  root_entry_id: string;
  updated_count: number;
  created_count: number;
  deleted_count: number;
  locked_paid_count: number;
  current_total_amount: string;
  projected_total_amount: string;
  updated_entry_ids: string[];
  created_installments: number[];
  deleted_entry_ids: string[];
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

export type BankCatalogItem = {
  bank_code: string | null;
  bank_name: string;
  account_type_default: string | null;
};

export type BankAccount = {
  id: string;
  tenant_id: string;
  bank_code: string | null;
  bank_name: string;
  branch: string | null;
  account_number: string | null;
  account_type: string;
  nickname: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type CashRegister = {
  id: string;
  tenant_id: string;
  bank_account_id: string;
  opened_at: string;
  opened_by_user_id: string | null;
  opening_balance: string;
  closed_at: string | null;
  closed_by_user_id: string | null;
  closing_balance: string | null;
  calculated_balance: string | null;
  discrepancy: string | null;
  status: string;
  notes: string | null;
};

export type CashRegisterSummary = {
  open_registers: number;
  total_opening_balance: string;
  total_calculated_balance: string;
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
