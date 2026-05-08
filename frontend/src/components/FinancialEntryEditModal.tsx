import { type FormEvent, useEffect, useMemo, useState } from "react";
import { apiJson } from "../api/client";
import { useDeleteFinancialEntry } from "../hooks/useDeleteFinancialEntry";
import { useFinancialEntrySeries } from "../hooks/useFinancialEntrySeries";
import { formatBRL } from "../lib/format";
import type {
  FinancialEntry,
  FinancialEntrySeriesEditPayload,
  FinancialEntrySeriesPreview,
  FinancialEntrySeriesItem,
} from "../types/finance";
import { ConfirmDeleteModal } from "./ConfirmDeleteModal";

type Props = {
  token: string;
  entry: FinancialEntry;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

export function FinancialEntryEditModal({ token, entry, onClose, onSaved }: Props) {
  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState("");
  const [transactionDate, setTransactionDate] = useState("");
  const [seriesKind, setSeriesKind] = useState<"parcelado" | "recorrente">("parcelado");
  const [installmentTotal, setInstallmentTotal] = useState("");
  const [vehicleId, setVehicleId] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [loadingParent, setLoadingParent] = useState(false);
  const [preview, setPreview] = useState<FinancialEntrySeriesPreview | null>(null);
  const [showConfirmApply, setShowConfirmApply] = useState(false);
  const [targetEntryId, setTargetEntryId] = useState(entry.parent_entry_id ?? entry.id);
  const [confirmDeleteItem, setConfirmDeleteItem] = useState<FinancialEntrySeriesItem | null>(null);
  const { series, loading } = useFinancialEntrySeries(targetEntryId, token);
  const { deleteEntry, deletingId } = useDeleteFinancialEntry(token);
  const isSeries = useMemo(
    () => !!entry.parent_entry_id || entry.series_kind !== "pontual" || !!entry.installment_total,
    [entry.parent_entry_id, entry.series_kind, entry.installment_total],
  );

  useEffect(() => {
    const parentId = entry.parent_entry_id ?? entry.id;
    setTargetEntryId(parentId);
    setLoadingParent(true);
    apiJson<FinancialEntry>(`/finance/entries/${parentId}`, { token })
      .then((parent) => {
        setDescription(parent.description ?? "");
        setAmount(parent.amount);
        setTransactionDate(parent.data_competencia);
        setVehicleId(parent.vehicle_id ?? "");
        setCategoryId(parent.vehicle_cost_category_id ?? "");
        setInstallmentTotal(String(parent.installment_total ?? ""));
        setSeriesKind(parent.series_kind === "recorrente" ? "recorrente" : "parcelado");
      })
      .catch(() => {
        setDescription(entry.description ?? "");
        setAmount(entry.amount);
        setTransactionDate(entry.data_competencia);
        setVehicleId(entry.vehicle_id ?? "");
        setCategoryId(entry.vehicle_cost_category_id ?? "");
        setInstallmentTotal(String(entry.installment_total ?? ""));
        setSeriesKind(entry.series_kind === "recorrente" ? "recorrente" : "parcelado");
      })
      .finally(() => setLoadingParent(false));
    setReason("");
    setError(null);
    setPreview(null);
    setShowConfirmApply(false);
  }, [entry, token]);

  function buildSeriesPayload(): FinancialEntrySeriesEditPayload {
    return {
      description: description.trim() || null,
      amount: amount.trim() || null,
      transaction_date: transactionDate.trim() || null,
      installment_total: installmentTotal.trim() ? Number.parseInt(installmentTotal, 10) : null,
      series_kind: seriesKind,
      vehicle_id: vehicleId.trim() || null,
      category_id: categoryId.trim() || null,
      reason: reason.trim(),
    };
  }

  async function onPreviewSeries(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!reason.trim()) {
      setError("Motivo da edição é obrigatório.");
      return;
    }
    try {
      const data = await apiJson<FinancialEntrySeriesPreview>(
        `/finance/financial-entries/${targetEntryId}/series-preview`,
        {
          method: "POST",
          token,
          body: JSON.stringify(buildSeriesPayload()),
        },
      );
      setPreview(data);
      setShowConfirmApply(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao gerar preview.");
    }
  }

  async function onApplySeries() {
    setSaving(true);
    try {
      await apiJson<FinancialEntry>(`/finance/financial-entries/${targetEntryId}/series`, {
        method: "PATCH",
        token,
        body: JSON.stringify(buildSeriesPayload()),
      });
      await onSaved();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar edição.");
    } finally {
      setSaving(false);
    }
  }

  async function onSubmitSingle(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await apiJson<FinancialEntry>(`/finance/financial-entries/${targetEntryId}`, {
        method: "PATCH",
        token,
        body: JSON.stringify({
          description: description.trim() || null,
          amount: amount.trim() || null,
          transaction_date: transactionDate.trim() || null,
          reason: reason.trim(),
        }),
      });
      await onSaved();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar edição.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <div className="modal-overlay">
        <div className="modal-panel">
        <h3>{isSeries ? "Editar série" : "Editar lançamento"}</h3>
        <p className="muted">{loadingParent ? "Carregando lançamento pai..." : `Atual: ${formatBRL(amount || "0")}`}</p>
        <form onSubmit={isSeries ? onPreviewSeries : onSubmitSingle} className="finance-form">
          {error ? <p className="error">{error}</p> : null}
          <label>
            Valor (R$)
            <input value={amount} onChange={(e) => setAmount(e.target.value)} inputMode="decimal" required />
          </label>
          <label>
            Data da transação
            <input
              type="date"
              value={transactionDate}
              onChange={(e) => setTransactionDate(e.target.value)}
              required
            />
          </label>
          <label>
            Descrição
            <input value={description} onChange={(e) => setDescription(e.target.value)} />
          </label>
          {isSeries ? (
            <>
              <label>
                Tipo de série
                <select
                  value={seriesKind}
                  onChange={(e) => setSeriesKind(e.target.value as "parcelado" | "recorrente")}
                >
                  <option value="parcelado">Parcelado</option>
                  <option value="recorrente">Recorrente</option>
                </select>
              </label>
              <label>
                Número de parcelas
                <input
                  value={installmentTotal}
                  onChange={(e) => setInstallmentTotal(e.target.value)}
                  inputMode="numeric"
                  required
                />
              </label>
              <label>
                Veículo (id)
                <input value={vehicleId} onChange={(e) => setVehicleId(e.target.value)} />
              </label>
              <label>
                Categoria (id)
                <input value={categoryId} onChange={(e) => setCategoryId(e.target.value)} />
              </label>
            </>
          ) : null}
          <label>
            Motivo da edição
            <input value={reason} onChange={(e) => setReason(e.target.value)} required />
          </label>
          <div className="form-row">
            <button type="submit" className="btn primary btn-pill" disabled={saving}>
              {saving ? "Salvando..." : isSeries ? "Visualizar alterações" : "Salvar"}
            </button>
            <button type="button" className="btn btn-pill" onClick={onClose} disabled={saving}>
              Cancelar
            </button>
          </div>
        </form>
        <section style={{ marginTop: "1rem" }}>
          <h4>Série de parcelas</h4>
          {loading ? <p className="muted">Carregando série...</p> : null}
          {series && series.length > 1 ? (
            <>
              <div className="data-table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Parcela</th>
                      <th>Vencimento</th>
                      <th className="num">Valor</th>
                      <th>Status</th>
                      <th>Ação</th>
                    </tr>
                  </thead>
                  <tbody>
                    {series.map((item) => (
                      <tr key={item.id}>
                        <td>
                          {item.installment_index && item.installment_total
                            ? `${item.installment_index}/${item.installment_total}`
                            : "—"}
                        </td>
                        <td>{item.data_competencia}</td>
                        <td className="num">{formatBRL(item.amount)}</td>
                        <td>{item.status}</td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-pill"
                            disabled={!item.can_delete || deletingId === item.id}
                            onClick={() => setConfirmDeleteItem(item)}
                          >
                            Excluir
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="muted">
                {series.length} parcelas de {formatBRL(series[0]?.amount ?? "0")} ={" "}
                {formatBRL(
                  String(
                    series.reduce((acc, item) => acc + Number(item.amount.replace(",", ".")), 0),
                  ),
                )}
              </p>
            </>
          ) : (
            <p className="muted">Este lançamento não pertence a uma série parcelada.</p>
          )}
        </section>
        {showConfirmApply && preview ? (
          <section style={{ marginTop: "1rem" }}>
            <h4>Preview das alterações</h4>
            <p className="muted">
              Atualizações: {preview.updated_count} · Criações: {preview.created_count} · Exclusões:{" "}
              {preview.deleted_count} · Quitadas preservadas: {preview.locked_paid_count}
            </p>
            <p className="muted">
              Total atual: {formatBRL(preview.current_total_amount)} · Total projetado:{" "}
              {formatBRL(preview.projected_total_amount)}
            </p>
            <div className="form-row">
              <button type="button" className="btn primary btn-pill" onClick={() => void onApplySeries()}>
                Confirmar e aplicar
              </button>
            </div>
          </section>
        ) : null}
      </div>
      </div>
      <ConfirmDeleteModal
        open={!!confirmDeleteItem}
        installmentLabel={
          confirmDeleteItem?.installment_index && confirmDeleteItem?.installment_total
            ? `${confirmDeleteItem.installment_index}/${confirmDeleteItem.installment_total}`
            : "selecionada"
        }
        amount={confirmDeleteItem?.amount ?? "0"}
        onCancel={() => setConfirmDeleteItem(null)}
        onConfirm={async (deleteReason) => {
          if (!confirmDeleteItem) {
            return;
          }
          await deleteEntry({ id: confirmDeleteItem.id, reason: deleteReason });
          setConfirmDeleteItem(null);
          await onSaved();
        }}
      />
    </>
  );
}
