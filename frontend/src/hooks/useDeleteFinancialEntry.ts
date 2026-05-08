import { useState } from "react";
import { apiJson } from "../api/client";
import type { DeleteFinancialEntryRequest } from "../types/finance";

export function useDeleteFinancialEntry(token: string) {
  const [deletingId, setDeletingId] = useState<string | null>(null);

  async function deleteEntry(input: DeleteFinancialEntryRequest): Promise<void> {
    setDeletingId(input.id);
    try {
      await apiJson<void>(`/finance/financial-entries/${input.id}`, {
        method: "DELETE",
        token,
        body: JSON.stringify({ reason: input.reason }),
      });
    } finally {
      setDeletingId(null);
    }
  }

  return { deleteEntry, deletingId };
}
