import type { ReactNode } from "react";

type Props = {
  title: string;
  subtitle?: string;
  onClose: () => void;
  children: ReactNode;
  footer: ReactNode;
};

export function FullscreenModal({ title, subtitle, onClose, children, footer }: Props) {
  return (
    <div className="fullscreen-modal-overlay" role="dialog" aria-modal="true">
      <div className="fullscreen-modal-shell">
        <header className="fullscreen-modal-header">
          <div>
            <h2>{title}</h2>
            {subtitle ? <p className="muted">{subtitle}</p> : null}
          </div>
          <button type="button" className="btn btn-pill" onClick={onClose} aria-label="Fechar modal">
            ×
          </button>
        </header>
        <div className="fullscreen-modal-body">{children}</div>
        <footer className="fullscreen-modal-footer">{footer}</footer>
      </div>
    </div>
  );
}
