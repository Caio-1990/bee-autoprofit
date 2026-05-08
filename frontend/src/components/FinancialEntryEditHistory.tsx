import { useEffect, useState } from "react";
import { apiJson } from "../api/client";
import { formatBRL } from "../lib/format";
import type { FinancialEntryEditHistoryItem } from "../types/finance";

type Props = {
  token: string;
  entryId: string;
};

function formatField(field: string): string {
  if (field === "amount") {
    return "Valor";
  }
  if (field === "description") {
    return "Descrição";
  }
  if (field === "data_competencia") {
    return "Data da transação";
  }
  return field;
}

export function FinancialEntryEditHistory({ token, entryId }: Props) {
  const [items, setItems] = useState<FinancialEntryEditHistoryItem[] | null>(null);

  useEffect(() => {
    apiJson<FinancialEntryEditHistoryItem[]>(`/finance/financial-entries/${entryId}/edit-history`, { token })
      .then(setItems)
      .catch(() => setItems([]));
  }, [token, entryId]);

  if (!items || items.length === 0) {
    return <p className="muted">Sem histórico de edições.</p>;
  }

  return (
    <div>
      {items.map((item) => (
        <p key={item.id} className="muted" style={{ marginTop: "0.35rem" }}>
          {(item.edited_by_user_name ?? "Usuário")} alterou{" "}
          {Object.entries(item.changes_json)
            .map(([field, change]) =>
              field === "amount"
                ? `${formatField(field)} de ${formatBRL(change.old ?? "0")} para ${formatBRL(change.new ?? "0")}`
                : `${formatField(field)} de "${change.old ?? "—"}" para "${change.new ?? "—"}"`,
            )
            .join(", ")}{" "}
          em {new Date(item.edited_at).toLocaleDateString("pt-BR")} - Motivo: {item.reason}
        </p>
      ))}
    </div>
  );
}
