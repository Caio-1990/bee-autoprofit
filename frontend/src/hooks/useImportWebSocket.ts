import { useEffect, useRef, useState } from "react";

type ImportEvent = {
  importLogId: string;
  status: "running" | "completed" | "failed";
  vehicles_processed?: number;
  vehicles_total?: number;
  vehicles_created?: number;
  vehicles_updated?: number;
  vehicles_skipped?: number;
  error_message?: string;
};

type FinalImportEvent = ImportEvent & { status: "completed" | "failed" };

type ImportStatusPayload = {
  type: "import_status_update";
  tenant_id: string;
  data: ImportEvent;
};

type WsState = "idle" | "connecting" | "connected" | "completed" | "failed";

function getWebSocketBaseUrl(): string {
  const envBase = import.meta.env.VITE_API_BASE_URL?.toString().trim();
  if (envBase) {
    return envBase.replace(/\/api\/v1\/?$/u, "").replace(/\/$/u, "");
  }
  if (import.meta.env.DEV && import.meta.env.VITE_DEV_PROXY_TARGET) {
    return String(import.meta.env.VITE_DEV_PROXY_TARGET).replace(/\/$/u, "");
  }
  return window.location.origin;
}

export function useImportWebSocket(
  token: string | null,
  importLogId: string | null,
  onEvent: (event: FinalImportEvent) => void | Promise<void>,
) {
  const wsRef = useRef<WebSocket | null>(null);
  const onEventRef = useRef(onEvent);
  const [status, setStatus] = useState<WsState>("idle");

  useEffect(() => {
    onEventRef.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    if (!token || !importLogId) {
      setStatus("idle");
      return;
    }

    setStatus("connecting");
    const baseUrl = getWebSocketBaseUrl();
    const wsUrl = `${baseUrl.replace(/^http/u, "ws")}/ws/import-status?token=${encodeURIComponent(token)}`;
    const ws = new WebSocket(wsUrl);
    let heartbeatId: number | null = null;

    ws.onopen = () => {
      setStatus("connected");
      heartbeatId = window.setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send("ping");
        }
      }, 30_000);
    };

    ws.onmessage = (raw) => {
      if (raw.data === "pong") {
        return;
      }
      try {
        const payload = JSON.parse(String(raw.data)) as ImportStatusPayload;
        const eventData = payload.data;
        if (payload.type === "import_status_update" && eventData.importLogId === importLogId) {
          if (eventData.status === "running") {
            setStatus("connected");
            return;
          }
          setStatus(eventData.status);
          void onEventRef.current(eventData as FinalImportEvent);
          ws.close();
        }
      } catch {
        setStatus("failed");
      }
    };

    ws.onerror = () => {
      setStatus("failed");
    };

    ws.onclose = () => {
      if (heartbeatId != null) {
        window.clearInterval(heartbeatId);
      }
      wsRef.current = null;
    };

    wsRef.current = ws;
    return () => {
      if (heartbeatId != null) {
        window.clearInterval(heartbeatId);
      }
      if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) {
        ws.close();
      }
      wsRef.current = null;
    };
  }, [token, importLogId]);

  return { status };
}
