import type { ReactNode } from "react";

type HelpTipProps = {
  /** Texto curto para leitores de ecrã (ex.: tema do conteúdo do tooltip). */
  label: string;
  children: ReactNode;
};

/**
 * Informação extra ao hover ou foco (teclado), para não poluir o ecrã com parágrafos longos.
 */
export function HelpTip({ label, children }: HelpTipProps) {
  return (
    <span className="help-tip">
      <button type="button" className="help-tip-trigger" aria-label={label}>
        <span aria-hidden="true">i</span>
      </button>
      <span className="help-tip-panel" role="tooltip">
        {children}
      </span>
    </span>
  );
}
