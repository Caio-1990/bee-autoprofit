/** Espelha `ALLOWED_TRANSITIONS` do backend (Épico D). */

export const VEHICLE_STATE_LABEL: Record<string, string> = {
  rascunho: "Rascunho",
  em_preparacao: "Em preparação",
  disponivel: "Disponível",
  vendido: "Vendido",
  cancelado: "Cancelado",
};

const NEXT: Record<string, string[]> = {
  rascunho: ["em_preparacao", "disponivel", "cancelado"],
  em_preparacao: ["disponivel", "cancelado"],
  disponivel: ["em_preparacao", "vendido", "cancelado"],
  vendido: [],
  cancelado: [],
};

export function allowedNextStates(current: string): string[] {
  return NEXT[current] ?? [];
}

export function transitionNeedsReason(toState: string): boolean {
  return toState === "em_preparacao";
}
