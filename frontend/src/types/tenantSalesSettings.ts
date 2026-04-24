/** GET/PATCH /settings/sales */
export type TenantSalesSettings = {
  tenant_id: string;
  commission_sale_percent: string | null;
  commission_profit_percent: string | null;
  goal_monthly_revenue: string | null;
  goal_monthly_profit: string | null;
};
