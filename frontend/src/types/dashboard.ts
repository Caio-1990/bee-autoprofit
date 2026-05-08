import type { FinanceReportSummary } from "./finance";

export type TenantVehicleKpis = {
  vehicles_considered: number;
  sold_count: number;
  cancelled_count: number;
  in_pipeline_with_stock: number;
  avg_seconds_total_operational_sold: number | null;
  avg_seconds_in_preparation_sold: number | null;
  avg_seconds_disponivel_sold: number | null;
  vehicles_com_referencia_fipe: number;
  vehicles_com_codigo_fipe: number;
};

export type SalesMetrics = {
  calendar_year: number;
  calendar_month: number;
  sales_count: number;
  total_sales_amount: string;
  total_commission_in_month: string;
  goal_monthly_revenue: string | null;
  goal_monthly_profit: string | null;
};

export type DashboardOverview = {
  finance_report: FinanceReportSummary;
  vehicle_kpis: TenantVehicleKpis;
  sales_calendar: SalesMetrics;
  nota: string;
};

export type ProfitabilitySort =
  | "profit_desc"
  | "profit_asc"
  | "margin_desc"
  | "margin_asc"
  | "date_desc"
  | "date_asc";

export type VehicleProfitabilityRow = {
  sale_id: string;
  vehicle_id: string;
  brand: string;
  model: string;
  model_year: number | null;
  plate: string | null;
  sale_competence_date: string;
  total_sale_amount: string;
  cmv_total: string;
  gross_profit: string;
  margin_percent_on_sale: string | null;
  stock_seconds: number | null;
  /** J2: referência no cadastro do veículo */
  reference_fipe_price: string | null;
  fipe_reference_month: string | null;
  delta_venda_vs_fipe: string | null;
  percent_venda_sobre_fipe: string | null;
  fipe_position_label: string | null;
};

export type VehicleProfitabilityList = {
  date_from: string;
  date_to: string;
  sort: string;
  rows: VehicleProfitabilityRow[];
  nota: string;
  /** Nota sobre política de referência de preço; ausente em respostas antigas. */
  fipe_policy_note?: string;
};

export type VehicleInventoryItem = {
  vehicle_id: string;
  plate: string | null;
  brand: string;
  model: string;
  planned_sale_price: string | null;
  fipe_price: string | null;
  total_cost: string;
  using_cost_as_fallback: boolean;
};

export type InventoryValueSummary = {
  total_planned_value: string;
  total_fipe_value: string;
  difference: string;
  difference_percentage: number | null;
  vehicle_count: number;
  vehicles_without_planned_price: number;
  breakdown: VehicleInventoryItem[];
  fipe_policy_note?: string;
};
