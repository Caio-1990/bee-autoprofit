/** Pedido/resposta de POST /vehicles/{id}/sale (fecho de venda). */

export type FinancialEntryStatus = "pendente" | "pago" | "recebido";

export type VehicleSaleCloseRequest = {
  sale_competence_date: string;
  total_amount: string;
  data_pagamento: string | null;
  revenue_status: "pendente" | "recebido";
  /** Receita em N parcelas mensais (2–120); omitir = uma linha com o total. */
  revenue_installments?: number | null;
  notes?: string | null;
  seller_user_id?: string | null;
  /** Funcionário vendedor (Épico R). */
  seller_employee_id?: string | null;
};

export type SaleOut = {
  id: string;
  tenant_id: string;
  vehicle_id: string;
  sale_competence_date: string;
  total_amount: string;
  seller_user_id: string | null;
  employee_id?: string | null;
  notes: string | null;
  created_by_user_id: string | null;
  created_at: string;
};

export type VehicleSaleCloseResponse = {
  sale: SaleOut;
  financial_entry_ids: string[];
  nota?: string;
};

/** GET /finance/sales/{sale_id} (H3). */
export type SaleLedgerLine = {
  id: string;
  tipo: string;
  amount: string;
  category: string | null;
  counterpart_entry_id: string | null;
};

export type SaleDetail = {
  sale: SaleOut;
  total_receitas: string;
  total_comissoes: string;
  total_estornos: string;
  tem_estorno: boolean;
  linhas: SaleLedgerLine[];
  nota?: string;
};

/** POST /finance/sales/{sale_id}/storno */
export type SaleStornoCreate = {
  counterpart_entry_id: string;
  amount: string;
  data_competencia: string;
  data_pagamento: string | null;
  status: "pendente" | "pago";
  description?: string | null;
};
