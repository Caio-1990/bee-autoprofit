/** GET /auth/me */
export type AuthMe = {
  id: string;
  tenant_id: string;
  email: string;
  role: string;
  vehicle_scope: string;
  permission_overrides: Record<string, boolean> | null;
  is_active: boolean;
  totp_enabled: boolean;
  force_2fa_setup: boolean;
  capabilities: string[];
  tenant_crm_integration_enabled: boolean;
};
