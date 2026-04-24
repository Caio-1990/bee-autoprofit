import { useCallback, useEffect, useState } from "react";

function isStandalone(): boolean {
  const nav = window.navigator as Navigator & { standalone?: boolean };
  return (
    window.matchMedia("(display-mode: standalone)").matches ||
    window.matchMedia("(display-mode: window-controls-overlay)").matches ||
    nav.standalone === true
  );
}

function isLikelyIos(): boolean {
  return /iPad|iPhone|iPod/.test(navigator.userAgent);
}

/** Botão explícito para instalação PWA (Chrome/Edge) ou instruções curtas (Safari iOS). */
export function PwaInstallButton({ compact = false }: { compact?: boolean }) {
  const [deferred, setDeferred] = useState<BeforeInstallPromptEvent | null>(null);
  const [busy, setBusy] = useState(false);
  const [iosHelpOpen, setIosHelpOpen] = useState(false);

  useEffect(() => {
    if (isStandalone()) {
      return;
    }
    const onBeforeInstall = (e: Event) => {
      e.preventDefault();
      setDeferred(e as BeforeInstallPromptEvent);
    };
    window.addEventListener("beforeinstallprompt", onBeforeInstall);
    return () => window.removeEventListener("beforeinstallprompt", onBeforeInstall);
  }, []);

  useEffect(() => {
    const onInstalled = () => setDeferred(null);
    window.addEventListener("appinstalled", onInstalled);
    return () => window.removeEventListener("appinstalled", onInstalled);
  }, []);

  const onInstallClick = useCallback(async () => {
    if (!deferred) {
      return;
    }
    setBusy(true);
    try {
      await deferred.prompt();
      await deferred.userChoice;
    } finally {
      setBusy(false);
      setDeferred(null);
    }
  }, [deferred]);

  if (isStandalone()) {
    return null;
  }

  if (deferred) {
    return (
      <button
        type="button"
        className={compact ? "btn ghost btn-sm" : "btn ghost"}
        onClick={onInstallClick}
        disabled={busy}
        title="Adicionar Bee AutoProfit ao ecrã inicial"
      >
        {busy ? "A instalar…" : "Instalar app"}
      </button>
    );
  }

  if (isLikelyIos()) {
    return (
      <div className={`pwa-install-ios${compact ? " pwa-install-ios--compact" : ""}`}>
        <button
          type="button"
          className={compact ? "btn ghost btn-sm" : "btn ghost"}
          onClick={() => setIosHelpOpen((v) => !v)}
          aria-expanded={iosHelpOpen}
        >
          Instalar no ecrã
        </button>
        {iosHelpOpen ? (
          <p className="muted pwa-ios-hint">
            No Safari: toque em <strong>Partilhar</strong> e depois em{" "}
            <strong>Adicionar ao ecrã principal</strong>.
          </p>
        ) : null}
      </div>
    );
  }

  return null;
}
