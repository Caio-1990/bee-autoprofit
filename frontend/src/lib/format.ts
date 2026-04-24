export function pad2(n: number): string {
  return String(n).padStart(2, "0");
}

export function toISODate(d: Date): string {
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}

/** Primeiro e último dia do mês `yyyy-mm`. */
export function monthRangeISO(ym: string): { from: string; to: string; year: number; month: number } {
  const [ys, ms] = ym.split("-");
  const year = Number(ys);
  const month = Number(ms);
  const first = new Date(year, month - 1, 1);
  const last = new Date(year, month, 0);
  return { from: toISODate(first), to: toISODate(last), year, month };
}

export function currentMonthInputValue(): string {
  const d = new Date();
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}`;
}

export function formatBRL(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  const n = typeof value === "string" ? Number(value) : value;
  if (Number.isNaN(n)) {
    return String(value);
  }
  return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(n);
}

/** Converte string tipo ``R$ 15.000,00`` (BrasilAPI FIPE) para ``15000.00`` para JSON/API. */
export function brApiValorToDecimalString(valor: string): string | null {
  const trimmed = valor.trim();
  if (!trimmed) {
    return null;
  }
  const noSymbol = trimmed.replace(/R\$\s?/i, "").trim();
  const only = noSymbol.replace(/\./g, "").replace(",", ".");
  const n = Number(only);
  if (!Number.isFinite(n)) {
    return null;
  }
  return String(n);
}

export function formatDurationSeconds(sec: number | null | undefined): string {
  if (sec == null || sec <= 0 || Number.isNaN(sec)) {
    return "—";
  }
  const d = Math.floor(sec / 86400);
  const h = Math.floor((sec % 86400) / 3600);
  const m = Math.floor((sec % 3600) / 60);
  if (d > 0) {
    return `${d}d ${h}h`;
  }
  if (h > 0) {
    return `${h}h ${m}m`;
  }
  return `${m}m`;
}
