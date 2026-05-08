export type EmployeeType = "vendedor" | "mecanico" | "gerente" | "assistente" | "outro";

export type CommissionType = "percentage" | "fixed_value" | "hybrid";

export type SalespersonConfig = {
  id: string;
  employee_id: string;
  commission_type: CommissionType;
  commission_rate?: string | null;
  commission_fixed_value?: string | null;
  monthly_sales_target?: string | null;
  created_at: string;
  updated_at: string;
};

export type EmployeeOut = {
  id: string;
  tenant_id: string;
  full_name: string;
  cpf: string;
  email?: string | null;
  phone?: string | null;
  employee_type: EmployeeType;
  is_active: boolean;
  hire_date?: string | null;
  termination_date?: string | null;
  user_id?: string | null;
  user_email?: string | null;
  salesperson_config?: SalespersonConfig | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
};
