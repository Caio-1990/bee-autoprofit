export type VehicleOut = {
  id: string;
  tenant_id: string;
  brand: string;
  model: string;
  model_year: number | null;
  plate: string | null;
  purchase_amount: string | null;
  fipe_codigo: string | null;
  reference_fipe_price: string | null;
  fipe_reference_month: string | null;
  state: string;
  stock_start_at: string | null;
  assigned_user_id: string | null;
  notes: string | null;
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
