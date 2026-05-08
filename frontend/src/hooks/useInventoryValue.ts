import { useCallback, useEffect, useState } from "react";
import { apiJson, ApiError } from "../api/client";
import type { InventoryValueSummary } from "../types/dashboard";

const REFRESH_MS = 60_000;

export function useInventoryValue(token: string | null) {
  const [data, setData] = useState<InventoryValueSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    if (!token) {
      setData(null);
      setError(null);
      setForbidden(false);
      return;
    }
    setLoading(true);
    setError(null);
    setForbidden(false);
    try {
      const res = await apiJson<InventoryValueSummary>("/dashboard/inventory-value", { token });
      setData(res);
    } catch (e) {
      if (e instanceof ApiError && e.status === 403) {
        setForbidden(true);
        setData(null);
      } else {
        setData(null);
        setError(e instanceof ApiError ? e.message : "Erro ao carregar valor de stock.");
      }
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    void load();
    if (!token) {
      return undefined;
    }
    const id = window.setInterval(() => void load(), REFRESH_MS);
    return () => window.clearInterval(id);
  }, [token, load]);

  return { data, error, forbidden, loading, refetch: load };
}
