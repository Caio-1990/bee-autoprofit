/** Regista o SW mínimo em produção (L2 PWA). Em dev fica desligado para não interferir com o HMR. */
export function registerServiceWorker(): void {
  if (!import.meta.env.PROD || !("serviceWorker" in navigator)) {
    return;
  }
  window.addEventListener("load", () => {
    void navigator.serviceWorker
      .register("/sw.js", { scope: "/" })
      .catch(() => {
        /* ignorar — instalação PWA ainda pode funcionar em browsers sem SW */
      });
  });
}
