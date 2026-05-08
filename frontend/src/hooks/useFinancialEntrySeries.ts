import { useEffect, useState } from "react";
import { apiJson } from "../api/client";
import type { FinancialEntrySeriesItem } from "../types/finance";

export function useFinancialEntrySeries(entryId: string | null, token: string | null) {
  const [series, setSeries] = useState<FinancialEntrySeriesItem[] | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!entryId || !token) {
      setSeries(null);
      return;
    }
    setLoading(true);
    apiJson<FinancialEntrySeriesItem[]>(`/finance/financial-entries/${entryId}/series`, { token })
      .then(setSeries)
      .catch(() => setSeries([]))
      .finally(() => setLoading(false));
  }, [entryId, token]);

  return { series, loading };
}
