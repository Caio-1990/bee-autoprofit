/** `PurchaseSimulationResponse` (API) — decimais como string. */
export type PurchaseSimulationResponse = {
  total_estimated_cost: string;
  expected_sale_price: string;
  estimated_gross_profit: string;
  margin_percent_on_sale: string | null;
  roi_percent_on_invested: string | null;
  viability: string;
  margin_note: string;
  fipe_delta_vs_expected_sale: string | null;
  fipe_comparison_note: string | null;
  fipe_resolvido_via_brasilapi: boolean;
  fipe_codigo_consultado: string | null;
  fipe_tabela_referencia_utilizada: number | null;
  fipe_mes_referencia: string | null;
  fipe_modelo_resumo: string | null;
  fipe_variantes_retornadas: number | null;
  nota: string;
};
