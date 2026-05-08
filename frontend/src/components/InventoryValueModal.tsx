import { useEffect } from "react";
import { Link } from "react-router-dom";
import { formatBRL } from "../lib/format";
import type { InventoryValueSummary, VehicleInventoryItem } from "../types/dashboard";

function effectivePlanned(row: VehicleInventoryItem): string {
  if (!row.using_cost_as_fallback && row.planned_sale_price != null && row.planned_sale_price !== "") {
    return row.planned_sale_price;
  }
  return row.total_cost;
}

function rowDiffParts(row: VehicleInventoryItem): {
  amountStr: string;
  pctStr: string | null;
  amount: number | null;
} {
  const plan = toNum(effectivePlanned(row));
  const fipe = row.fipe_price != null && row.fipe_price !== "" ? toNum(row.fipe_price) : null;
  if (fipe == null || fipe <= 0) {
    return { amountStr: "—", pctStr: null, amount: null };
  }
  const d = plan - fipe;
  const sign = d >= 0 ? "+" : "";
  return {
    amountStr: `${sign}${formatBRL(String(d.toFixed(2)))}`,
    pctStr: `${new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2, minimumFractionDigits: 2 }).format((d / fipe) * 100)}%`,
    amount: d,
  };
}

function toNum(s: string): number {
  const n = Number(s);
  return Number.isFinite(n) ? n : 0;
}

function breakdownToCsv(summary: InventoryValueSummary): string {
  const sep = ";";
  const h = [
    "vehicle_id",
    "plate",
    "brand",
    "model",
    "planned_effective",
    "fipe",
    "total_cost",
    "fallback_custo",
  ];
  const lines = [h.join(sep)];
  for (const row of summary.breakdown) {
    lines.push(
      [
        row.vehicle_id,
        row.plate ?? "",
        row.brand,
        row.model,
        effectivePlanned(row),
        row.fipe_price ?? "",
        row.total_cost,
        row.using_cost_as_fallback ? "sim" : "não",
      ].join(sep),
    );
  }
  return `\ufeff${lines.join("\n")}`;
}

function downloadCsv(summary: InventoryValueSummary) {
  const blob = new Blob([breakdownToCsv(summary)], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `valor-estoque-${new Date().toISOString().slice(0, 10)}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

type Props = {
  open: boolean;
  onClose: () => void;
  summary: InventoryValueSummary | null;
};

export function InventoryValueModal({ open, onClose, summary }: Props) {
  useEffect(() => {
    if (!open) {
      return undefined;
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open || !summary) {
    return null;
  }

  return (
    <div
      className="modal-backdrop"
      role="presentation"
      onClick={onClose}
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(0,0,0,0.45)",
        zIndex: 200,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "1rem",
      }}
    >
      <div
        className="modal-panel inventory-value-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="inventory-modal-title"
        onClick={(e) => e.stopPropagation()}
        style={{
          background: "var(--panel-bg)",
          borderRadius: "var(--radius-md)",
          maxWidth: "56rem",
          width: "100%",
          maxHeight: "90vh",
          overflow: "auto",
          padding: "1.25rem",
          boxShadow: "var(--shadow-lg)",
        }}
      >
        <header style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "1rem" }}>
          <div>
            <h2 id="inventory-modal-title" className="section-title" style={{ margin: 0 }}>
              Valor do stock — detalhe
            </h2>
            <p className="muted" style={{ margin: "0.35rem 0 0", fontSize: "0.85rem" }}>
              Veículos em rascunho, preparação ou disponível. Valor planejado efetivo = preço pretendido ou custo total
              quando não há preço.
            </p>
          </div>
          <button type="button" className="btn btn-pill" onClick={onClose} aria-label="Fechar">
            Fechar
          </button>
        </header>

        <div className="data-table-wrap" style={{ marginTop: "1rem" }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Veículo</th>
                <th className="num">Planejado (efetivo)</th>
                <th className="num">FIPE</th>
                <th className="num">Δ / %</th>
                <th>Nota</th>
              </tr>
            </thead>
            <tbody>
              {summary.breakdown.map((row) => {
                const diff = rowDiffParts(row);
                const neg = diff.amount != null && diff.amount < 0;
                return (
                  <tr key={row.vehicle_id}>
                    <td>
                      <Link to={`/vehicles/${row.vehicle_id}`}>
                        <strong>
                          {row.brand} {row.model}
                        </strong>
                      </Link>
                      {row.plate ? (
                        <span className="muted" style={{ display: "block", fontSize: "0.8rem" }}>
                          {row.plate}
                        </span>
                      ) : null}
                    </td>
                    <td className="num">{formatBRL(effectivePlanned(row))}</td>
                    <td className="num">
                      {row.fipe_price != null && row.fipe_price !== "" ? formatBRL(row.fipe_price) : "—"}
                    </td>
                    <td
                      className="num"
                      style={{
                        color: diff.amount == null ? undefined : neg ? "var(--danger)" : "var(--success)",
                      }}
                    >
                      {diff.amountStr}
                      {diff.pctStr ? (
                        <span className="muted" style={{ display: "block", fontSize: "0.75rem" }}>
                          {diff.pctStr}
                        </span>
                      ) : null}
                    </td>
                    <td style={{ fontSize: "0.82rem" }}>
                      {row.using_cost_as_fallback ? <span className="muted">Custo como estimativa</span> : null}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <footer
          className="inventory-modal-footer"
          style={{
            marginTop: "1rem",
            paddingTop: "1rem",
            borderTop: "1px solid var(--border)",
            display: "flex",
            flexWrap: "wrap",
            gap: "0.75rem",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <p className="muted" style={{ margin: 0, fontSize: "0.85rem" }}>
            Totais: planejado <strong>{formatBRL(summary.total_planned_value)}</strong> · FIPE (soma refs.){" "}
            <strong>{formatBRL(summary.total_fipe_value)}</strong> · Δ{" "}
            <strong>{formatBRL(summary.difference)}</strong>
            {summary.difference_percentage != null ? (
              <>
                {" "}
                (
                {summary.difference_percentage >= 0 ? "+" : ""}
                {new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2, minimumFractionDigits: 2 }).format(
                  summary.difference_percentage,
                )}
                %)
              </>
            ) : null}
          </p>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button type="button" className="btn btn-pill" onClick={() => downloadCsv(summary)}>
              Exportar CSV
            </button>
          </div>
        </footer>
        {summary.fipe_policy_note ? (
          <p className="muted" style={{ marginTop: "0.75rem", fontSize: "0.8rem" }}>
            {summary.fipe_policy_note}
          </p>
        ) : null}
      </div>
    </div>
  );
}
