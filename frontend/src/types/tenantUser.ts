/** GET/PATCH /users — utilizador na loja (com capacidades efectivas). */
export type TenantUser = {
  id: string;
  tenant_id: string;
  email: string;
  role: string;
  vehicle_scope: string;
  permission_overrides: Record<string, boolean> | null;
  is_active: boolean;
  capabilities: string[];
};
