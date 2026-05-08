export type CommissionPaymentStatus = "pending" | "paid" | "cancelled";

export interface CommissionEntryOut {
  id: string;
  sale_id: string;
  salesperson_id: string;
  salesperson_name: string;
  sale_competence_date: string;
  sale_amount: string;
  commission_type: string;
  commission_rate?: string | null;
  commission_fixed_value?: string | null;
  commission_amount: string;
  payment_status: CommissionPaymentStatus;
  paid_at?: string | null;
  created_at: string;
}

export interface CommissionSummaryOut {
  total_pending: string;
  total_paid: string;
  total_cancelled: string;
  count_pending: number;
  count_paid: number;
}

export interface SalespersonPerformanceOut {
  employee_id: string;
  employee_name: string;
  month: string;
  total_sales: string;
  sales_count: number;
  monthly_target?: string | null;
  target_percentage?: number | null;
  total_commissions: string;
  commissions_paid: string;
  commissions_pending: string;
}
