/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string;
  /** Só o servidor Vite lê (vite.config) — destino do proxy /api. */
  readonly VITE_DEV_PROXY_TARGET?: string;
}

/** Evento não incluído em todas as versões de lib.dom; usado pelo fluxo PWA “Instalar”. */
interface BeforeInstallPromptEvent extends Event {
  readonly platforms: string[];
  readonly userChoice: Promise<{ outcome: "accepted" | "dismissed"; platform: string }>;
  prompt(): Promise<void>;
}

interface WindowEventMap {
  beforeinstallprompt: BeforeInstallPromptEvent;
}
