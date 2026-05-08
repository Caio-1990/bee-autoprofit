export type VehicleOut = {
  id: string;
  tenant_id: string;
  brand: string;
  model: string;
  model_year: number | null;
  plate: string | null;
  purchase_amount: string | null;
  planned_sale_price?: string | null;
  min_sale_margin_percent: string;
  fipe_codigo: string | null;
  reference_fipe_price: string | null;
  fipe_reference_month: string | null;
  min_sale_total_cost?: string | null;
  min_sale_price?: string | null;
  min_sale_fipe_delta?: string | null;
  state: string;
  stock_start_at: string | null;
  assigned_user_id: string | null;
  notes: string | null;
  external_reference?: string | null;
  imported_from?: string | null;
  last_import_sync?: string | null;
  mileage_km?: number | null;
  color?: string | null;
  fuel_type?: string | null;
  transmission?: string | null;
  created_at: string;
  updated_at: string;
};

export type VehicleTransitionOut = {
  id: string;
  vehicle_id: string;
  from_state: string;
  to_state: string;
  reason: string | null;
  actor_user_id: string | null;
  occurred_at: string;
};

export type VehicleCmvSummary = {
  vehicle_id: string;
  purchase_amount_cadastro: string | null;
  total_despesas_lançamentos: string;
  by_category: { slug: string; name: string; total: string }[];
  cmv_total: string;
  nota: string;
};

export type VehicleMinSalePrice = {
  vehicle_id: string;
  purchase_amount_cadastro: string;
  direct_costs_total: string;
  cmv_total: string;
  allocated_total: string;
  total_cost: string;
  breakeven_price: string;
  min_price_5pct_margin: string;
  margin_percent_used: string;
  reference_fipe_price: string | null;
  fipe_vs_cost_delta: string | null;
};
