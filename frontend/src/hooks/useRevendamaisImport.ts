import { useCallback, useEffect, useRef, useState } from "react";
import { apiJson, ApiError } from "../api/client";
import type { ImportStartedResponse } from "../types/integrations";
import { useImportWebSocket } from "./useImportWebSocket";

export type RevendamaisImportState = {
  busy: boolean;
  message: string | null;
  error: string | null;
  run: () => Promise<void>;
  clearFeedback: () => void;
};

export function useRevendamaisImport(
  token: string | null,
  onCompleted?: () => void | Promise<void>,
): RevendamaisImportState {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [importLogId, setImportLogId] = useState<string | null>(null);
  const finalEventHandledRef = useRef(false);

  const finishCompletedImport = useCallback(
    async (event?: { vehicles_created?: number; vehicles_updated?: number }) => {
      if (finalEventHandledRef.current) {
        return;
      }
      finalEventHandledRef.current = true;
      setMessage(
        event
          ? `Sincronizado: ${event.vehicles_created ?? 0} novos, ${event.vehicles_updated ?? 0} atualizados.`
          : "Importação concluída.",
      );
      setBusy(false);
      setImportLogId(null);
      await onCompleted?.();
    },
    [onCompleted],
  );

  const handleWsEvent = useCallback(
    async (event: {
      importLogId: string;
      status: "completed" | "failed";
      vehicles_created?: number;
      vehicles_updated?: number;
      error_message?: string;
    }) => {
      if (event.status === "failed") {
        finalEventHandledRef.current = true;
        setError(event.error_message || "Importação falhou.");
        setMessage(null);
        setBusy(false);
        setImportLogId(null);
        return;
      }
      await finishCompletedImport(event);
    },
    [finishCompletedImport],
  );

  const { status: wsStatus } = useImportWebSocket(token, importLogId, handleWsEvent);

  useEffect(() => {
    if (wsStatus === "completed") {
      void finishCompletedImport();
    }
  }, [wsStatus, finishCompletedImport]);

  const clearFeedback = useCallback(() => {
    setMessage(null);
    setError(null);
  }, []);

  const run = useCallback(async () => {
    if (!token) {
      return;
    }
    setError(null);
    setMessage(null);
    setBusy(true);
    setImportLogId(null);
    finalEventHandledRef.current = false;
    try {
      const res = await apiJson<ImportStartedResponse>("/integrations/revendamais/import", {
        method: "POST",
        token,
        body: JSON.stringify({}),
      });
      setMessage("Importação em andamento... Aguarde.");
      setImportLogId(res.import_log_id);
    } catch (e) {
      if (e instanceof ApiError && e.status === 503) {
        setError(
          e.message ||
            "Fila de importação indisponível. Configure Redis/ARQ e o worker (ver documentação da API).",
        );
      } else if (e instanceof ApiError && e.status === 409) {
        setError("Já existe uma importação em curso para esta loja.");
      } else {
        setError(
          e instanceof ApiError ? e.message : e instanceof Error ? e.message : "Erro ao sincronizar.",
        );
      }
      setBusy(false);
    }
  }, [token, onCompleted]);

  return { busy, message, error, run, clearFeedback };
}
