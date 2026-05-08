import { type FormEvent, useEffect, useMemo, useState } from "react";
import { apiJson } from "../api/client";
import { useDeleteFinancialEntry } from "../hooks/useDeleteFinancialEntry";
import { useFinancialEntrySeries } from "../hooks/useFinancialEntrySeries";
import { formatBRL } from "../lib/format";
import type {
  FinancialEntry,
  FinancialEntrySeriesEditPayload,
  FinancialEntrySeriesItem,
  FinancialEntrySeriesPreview,
  VehicleCostCategory,
} from "../types/finance";
import type { VehicleOut } from "../types/vehicles";
import { ConfirmDeleteModal } from "./ConfirmDeleteModal";
import { FullscreenModal } from "./FullscreenModal";

type Props = {
  token: string;
  entry: FinancialEntry;
  vehicles: VehicleOut[];
  costCategories: VehicleCostCategory[];
  onClose: () => void;
  onSaved: () => Promise<void>;
};

type SeriesMode = "unica" | "parcelado" | "recorrente";

export function FinancialEntryEditFullscreen({
  token,
  entry,
  vehicles,
  costCategories,
  onClose,
  onSaved,
}: Props) {
  const [loadingParent, setLoadingParent] = useState(false);
  const [targetEntry, setTargetEntry] = useState<FinancialEntry>(entry);
  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState("");
  const [transactionDate, setTransactionDate] = useState("");
  const [seriesMode, setSeriesMode] = useState<SeriesMode>("unica");
  const [installmentTotal, setInstallmentTotal] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [vehicleId, setVehicleId] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [preview, setPreview] = useState<FinancialEntrySeriesPreview | null>(null);
  const [confirmDeleteItem, setConfirmDeleteItem] = useState<FinancialEntrySeriesItem | null>(null);
  const [showDeleteSeriesConfirm, setShowDeleteSeriesConfirm] = useState(false);
  const [deleteSeriesReason, setDeleteSeriesReason] = useState("");

  const rootEntryId = entry.parent_entry_id ?? entry.id;
  const { series, loading: loadingSeries } = useFinancialEntrySeries(rootEntryId, token);
  const { deleteEntry, deletingId } = useDeleteFinancialEntry(token);
  const isSeries = (series?.length ?? 0) > 1 || (entry.series_kind ?? "pontual") !== "pontual";

  useEffect(() => {
    setLoadingParent(true);
    apiJson<FinancialEntry>(`/finance/entries/${rootEntryId}`, { token })
      .then((parent) => {
        setTargetEntry(parent);
        setDescription(parent.description ?? "");
        setAmount(parent.amount);
        setTransactionDate(parent.data_competencia);
        setInstallmentTotal(parent.installment_total ? String(parent.installment_total) : "");
        setSeriesMode(
          parent.series_kind === "parcelado"
            ? "parcelado"
            : parent.series_kind === "recorrente"
              ? "recorrente"
              : "unica",
        );
        setCategoryId(parent.vehicle_cost_category_id ?? "");
        setVehicleId(parent.vehicle_id ?? "");
      })
      .catch(() => {
        setTargetEntry(entry);
        setDescription(entry.description ?? "");
        setAmount(entry.amount);
        setTransactionDate(entry.data_competencia);
        setInstallmentTotal(entry.installment_total ? String(entry.installment_total) : "");
        setSeriesMode(
          entry.series_kind === "parcelado"
            ? "parcelado"
            : entry.series_kind === "recorrente"
              ? "recorrente"
              : "unica",
        );
        setCategoryId(entry.vehicle_cost_category_id ?? "");
        setVehicleId(entry.vehicle_id ?? "");
      })
      .finally(() => setLoadingParent(false));
    setReason("");
    setError(null);
    setPreview(null);
    setShowDeleteSeriesConfirm(false);
    setDeleteSeriesReason("");
  }, [entry, rootEntryId, token]);

  const seriesTotalAmount = useMemo(() => {
    if (!series?.length) {
      return "0";
    }
    const total = series.reduce((acc, item) => acc + Number.parseFloat(item.amount), 0);
    return String(total);
  }, [series]);

  const currentInstallmentLabel = entry.installment_index && entry.installment_total
    ? `${entry.installment_index}/${entry.installment_total}`
    : undefined;

  function buildSeriesPayload(): FinancialEntrySeriesEditPayload {
    return {
      description: description.trim() || null,
      amount: amount.trim() || null,
      transaction_date: transactionDate.trim() || null,
      installment_total: installmentTotal.trim() ? Number.parseInt(installmentTotal, 10) : null,
      series_kind: seriesMode === "unica" ? null : seriesMode,
      category_id: categoryId || null,
      vehicle_id: vehicleId || null,
      reason: reason.trim(),
    };
  }

  async function onPreviewSeries() {
    setError(null);
    if (!reason.trim()) {
      setError("Motivo da edição é obrigatório.");
      return;
    }
    if (seriesMode === "unica") {
      setError("Para editar série, selecione Parcelado ou Recorrente.");
      return;
    }
    try {
      const data = await apiJson<FinancialEntrySeriesPreview>(
        `/finance/financial-entries/${targetEntry.id}/series-preview`,
        {
          method: "POST",
          token,
          body: JSON.stringify(buildSeriesPayload()),
        },
      );
      setPreview(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao gerar preview.");
    }
  }

  async function onSave(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!reason.trim()) {
      setError("Motivo da edição (obrigatório).");
      return;
    }
    setSaving(true);
    try {
      if (isSeries) {
        if (seriesMode === "unica") {
          throw new Error("Séries parceladas/recorrentes não podem ser salvas como única neste fluxo.");
        }
        await apiJson<FinancialEntry>(`/finance/financial-entries/${targetEntry.id}/series`, {
          method: "PATCH",
          token,
          body: JSON.stringify(buildSeriesPayload()),
        });
      } else {
        await apiJson<FinancialEntry>(`/finance/financial-entries/${targetEntry.id}`, {
          method: "PATCH",
          token,
          body: JSON.stringify({
            description: description.trim() || null,
            amount: amount.trim() || null,
            transaction_date: transactionDate.trim() || null,
            category_id: categoryId || null,
            reason: reason.trim(),
          }),
        });
      }
      await onSaved();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar alterações.");
    } finally {
      setSaving(false);
    }
  }

  async function onDeleteSeries() {
    if (!series?.length) {
      return;
    }
    const cannotDelete = series.filter((item) => !item.can_delete);
    if (cannotDelete.length > 0) {
      setError("Existem parcelas pagas/conciliadas; não é possível excluir a série completa.");
      return;
    }
    if (!deleteSeriesReason.trim()) {
      setError("Motivo da exclusão da série é obrigatório.");
      return;
    }
    setSaving(true);
    try {
      for (const item of series) {
        await deleteEntry({ id: item.id, reason: deleteSeriesReason.trim() });
      }
      await onSaved();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao excluir série completa.");
    } finally {
      setSaving(false);
    }
  }

  const footer = (
    <div className="fullscreen-modal-footer-grid">
      <div className="fullscreen-modal-footer-left">
        <button type="button" className="btn btn-pill" onClick={onClose} disabled={saving}>
          Cancelar
        </button>
        {isSeries ? (
          <button
            type="button"
            className="btn btn-pill btn-danger-outline"
            onClick={() => {
              console.log("[FinancialEntryEditFullscreen] clicar excluir série completa");
              setShowDeleteSeriesConfirm(true);
            }}
            disabled={saving}
          >
            Excluir série completa
          </button>
        ) : null}
      </div>
      <div className="fullscreen-modal-footer-right">
        {isSeries ? (
          <button type="button" className="btn btn-pill" onClick={() => void onPreviewSeries()} disabled={saving}>
            Visualizar alterações
          </button>
        ) : null}
        <button type="submit" form="financial-entry-edit-form" className="btn primary btn-pill" disabled={saving}>
          {saving ? "Salvando..." : "Salvar"}
        </button>
      </div>
    </div>
  );

  return (
    <>
      <FullscreenModal
        title={isSeries ? `Editar Série${currentInstallmentLabel ? ` - Parcela ${currentInstallmentLabel}` : ""}` : "Editar Lançamento"}
        subtitle={loadingParent ? "Carregando dados da série..." : undefined}
        onClose={onClose}
        footer={footer}
      >
        <form id="financial-entry-edit-form" className="fullscreen-edit-form" onSubmit={onSave}>
          {error ? <p className="error">{error}</p> : null}

          <section className="fullscreen-edit-section">
            <h3>Dados do lançamento</h3>
            <div className="fullscreen-edit-grid">
              <label>
                Descrição
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Descrição do lançamento"
                  rows={3}
                  autoFocus
                />
              </label>
              <label>
                Valor (R$)
                <input
                  type="text"
                  inputMode="decimal"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  placeholder="0,00"
                  required
                />
              </label>
              <label>
                Data da transação
                <input type="date" value={transactionDate} onChange={(e) => setTransactionDate(e.target.value)} required />
              </label>
              <label>
                Tipo de série
                <select value={seriesMode} onChange={(e) => setSeriesMode(e.target.value as SeriesMode)}>
                  <option value="unica">Única</option>
                  <option value="parcelado">Parcelado</option>
                  <option value="recorrente">Recorrente</option>
                </select>
              </label>
              {seriesMode !== "unica" ? (
                <label>
                  Número de parcelas
                  <input
                    type="number"
                    min={2}
                    max={120}
                    value={installmentTotal}
                    onChange={(e) => setInstallmentTotal(e.target.value)}
                    required
                  />
                </label>
              ) : null}
              <label>
                Categoria
                <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                  <option value="">— Selecionar —</option>
                  {costCategories.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Veículo vinculado (opcional)
                <select value={vehicleId} onChange={(e) => setVehicleId(e.target.value)}>
                  <option value="">— Não vincular —</option>
                  {vehicles.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.plate?.trim() || "sem placa"} · {item.brand} {item.model}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </section>

          {isSeries ? (
            <section className="fullscreen-edit-section">
              <h3>Parcelas da série ({series?.length ?? 0} parcelas)</h3>
              {loadingSeries ? (
                <p className="muted">Carregando parcelas...</p>
              ) : (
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
                        {(series ?? []).map((item, idx) => (
                          <tr key={item.id} className={idx % 2 ? "fullscreen-row-alt" : undefined}>
                            <td>
                              {item.installment_index && item.installment_total
                                ? `${item.installment_index}/${item.installment_total}`
                                : "—"}
                            </td>
                            <td>{item.data_competencia}</td>
                            <td className="num">{formatBRL(item.amount)}</td>
                            <td>
                              <span className={`status-badge ${item.can_delete ? "status-badge--pending" : "status-badge--paid"}`}>
                                {item.status}
                              </span>
                            </td>
                            <td>
                              <button
                                type="button"
                                className="btn btn-sm btn-pill btn-danger-outline"
                                disabled={!item.can_delete || deletingId === item.id || saving}
                                onClick={() => {
                                  console.log(
                                    "[FinancialEntryEditFullscreen] clicar excluir parcela",
                                    item.id,
                                  );
                                  setConfirmDeleteItem(item);
                                }}
                              >
                                Excluir
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <p className="muted">Total da série: {formatBRL(seriesTotalAmount)}</p>
                </>
              )}
            </section>
          ) : null}

          <section className="fullscreen-edit-section">
            <h3>Motivo da edição</h3>
            <label>
              Motivo da edição (obrigatório)
              <textarea
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Descreva o motivo da alteração..."
                rows={3}
                required
              />
            </label>
          </section>

          {preview ? (
            <section className="fullscreen-edit-section">
              <h3>Preview das alterações</h3>
              <p className="muted">
                {preview.updated_count} parcelas serão atualizadas, {preview.created_count} criadas e{" "}
                {preview.deleted_count} excluídas.
              </p>
              <p className="muted">
                Total atual: {formatBRL(preview.current_total_amount)} · Total projetado:{" "}
                {formatBRL(preview.projected_total_amount)}
              </p>
              {preview.locked_paid_count > 0 ? (
                <p className="error">
                  {preview.locked_paid_count} parcela(s) quitada(s) não serão alteradas em valor/data.
                </p>
              ) : null}
            </section>
          ) : null}
        </form>
      </FullscreenModal>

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
          console.log(
            "[FinancialEntryEditFullscreen] confirmar excluir parcela",
            confirmDeleteItem.id,
          );
          await deleteEntry({ id: confirmDeleteItem.id, reason: deleteReason });
          setConfirmDeleteItem(null);
          await onSaved();
          onClose();
        }}
      />

      {showDeleteSeriesConfirm ? (
        <div className="modal-overlay">
          <div className="modal-panel">
            <h3>Excluir série completa</h3>
            <p>
              Tem certeza que deseja excluir todas as {series?.length ?? 0} parcelas desta série?
              Valor total: {formatBRL(seriesTotalAmount)}.
            </p>
            <label style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
              Motivo da exclusão
              <textarea
                value={deleteSeriesReason}
                onChange={(e) => setDeleteSeriesReason(e.target.value)}
                rows={3}
                placeholder="Descreva o motivo da exclusão da série..."
              />
            </label>
            <div className="form-row" style={{ marginTop: "1rem" }}>
              <button
                type="button"
                className="btn btn-pill"
                onClick={() => setShowDeleteSeriesConfirm(false)}
                disabled={saving}
              >
                Cancelar
              </button>
              <button
                type="button"
                className="btn btn-pill btn-danger-outline"
                onClick={() => {
                  console.log(
                    "[FinancialEntryEditFullscreen] confirmar excluir série completa",
                    targetEntry.id,
                  );
                  void onDeleteSeries();
                }}
              >
                Confirmar exclusão
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
