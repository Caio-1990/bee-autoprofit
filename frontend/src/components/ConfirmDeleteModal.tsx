import { type FormEvent, useState } from "react";
import { formatBRL } from "../lib/format";

type Props = {
  open: boolean;
  installmentLabel: string;
  amount: string;
  onCancel: () => void;
  onConfirm: (reason: string) => Promise<void>;
};

export function ConfirmDeleteModal({ open, installmentLabel, amount, onCancel, onConfirm }: Props) {
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!open) {
    return null;
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!reason.trim()) {
      setError("Motivo da exclusão é obrigatório.");
      return;
    }
    setSubmitting(true);
    try {
      await onConfirm(reason.trim());
      setReason("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao excluir parcela.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="modal-overlay">
      <div className="modal-panel">
        <h3>Confirmar exclusão</h3>
        <p>
          Tem certeza que deseja excluir a parcela {installmentLabel} de {formatBRL(amount)}?
        </p>
        <form onSubmit={handleSubmit} className="finance-form">
          {error ? <p className="error">{error}</p> : null}
          <label>
            Motivo da exclusão
            <input value={reason} onChange={(e) => setReason(e.target.value)} required />
          </label>
          <div className="form-row">
            <button type="button" className="btn btn-pill" onClick={onCancel} disabled={submitting}>
              Cancelar
            </button>
            <button type="submit" className="btn primary btn-pill" disabled={submitting}>
              {submitting ? "Excluindo..." : "Confirmar exclusão"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
