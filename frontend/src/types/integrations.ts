export type RevendamaisConfig = {
  xml_url: string;
  enabled: boolean;
  last_sync_at: string | null;
};

export type ImportLogOut = {
  id: string;
  tenant_id: string;
  import_type: string;
  triggered_by: string;
  triggered_by_user_id: string | null;
  started_at: string;
  completed_at: string | null;
  status: string;
  vehicles_processed: number;
  vehicles_created: number;
  vehicles_updated: number;
  vehicles_skipped: number;
  error_message: string | null;
  xml_url: string | null;
};

export type ImportStartedResponse = {
  import_log_id: string;
  status?: string;
  job_id?: string | null;
};
