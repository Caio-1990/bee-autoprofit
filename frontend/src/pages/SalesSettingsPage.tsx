import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { HelpTip } from "../components/HelpTip";
import { apiJson, ApiError } from "../api/client";
import { formatBRL } from "../lib/format";
import { useAuthMe } from "../hooks/useAuthMe";
import type { TenantSalesSettings } from "../types/tenantSalesSettings";

function decimalToInput(v: string | null | undefined): string {
  if (v == null || v === "") {
    return "";
  }
  return v.replace(".", ",");
}

function inputToDecimalJson(s: string): number | null {
  const t = s.trim().replace(/\s/g, "").replace(",", ".");
  if (t === "") {
    return null;
  }
  const n = Number(t);
  if (Number.isNaN(n)) {
    throw new Error("Valor numérico inválido.");
  }
  return n;
}

function apiNum(s: string | null | undefined): number | null {
  if (s == null || s === "") {
    return null;
  }
  const n = Number(s);
  return Number.isNaN(n) ? null : n;
}

function sameNum(a: number | null, b: number | null): boolean {
  if (a === b) {
    return true;
  }
  if (a === null || b === null) {
    return false;
  }
  return Math.abs(a - b) < 1e-9;
}

export function SalesSettingsPage() {
  const { me } = useAuthMe();
  const canRead = me?.capabilities?.includes("settings.read") === true;
  const canWrite = me?.capabilities?.includes("settings.write") === true;

  const [row, setRow] = useState<TenantSalesSettings | null>(null);
  const [loadErr, setLoadErr] = useState<string | null>(null);
  const [salePct, setSalePct] = useState("");
  const [profitPct, setProfitPct] = useState("");
  const [goalRev, setGoalRev] = useState("");
  const [goalProf, setGoalProf] = useState("");
  const [saveErr, setSaveErr] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoadErr(null);
    const token = localStorage.getItem("bee-autoprofit-access-token");
    try {
      const r = await apiJson<TenantSalesSettings>("/settings/sales", { token });
      setRow(r);
      setSalePct(decimalToInput(r.commission_sale_percent));
      setProfitPct(decimalToInput(r.commission_profit_percent));
      setGoalRev(decimalToInput(r.goal_monthly_revenue));
      setGoalProf(decimalToInput(r.goal_monthly_profit));
    } catch (e) {
      setRow(null);
      setLoadErr(e instanceof ApiError ? e.message : "Não foi possível carregar definições.");
    }
  }, []);

  useEffect(() => {
    if (canRead) {
      void load();
    }
  }, [canRead, load]);

  async function onSave(e: React.FormEvent) {
    e.preventDefault();
    if (!canWrite) {
      return;
    }
    setSaveErr(null);
    setSaving(true);
    const token = localStorage.getItem("bee-autoprofit-access-token");
    if (!row) {
      return;
    }
    try {
      const commission_sale_percent = inputToDecimalJson(salePct);
      const commission_profit_percent = inputToDecimalJson(profitPct);
      const goal_monthly_revenue = inputToDecimalJson(goalRev);
      const goal_monthly_profit = inputToDecimalJson(goalProf);
      if (
        commission_sale_percent != null &&
        (commission_sale_percent < 0 || commission_sale_percent > 100)
      ) {
        throw new Error("Comissão sobre venda: use um valor entre 0 e 100.");
      }
      if (
        commission_profit_percent != null &&
        (commission_profit_percent < 0 || commission_profit_percent > 100)
      ) {
        throw new Error("Comissão sobre lucro: use um valor entre 0 e 100.");
      }
      if (goal_monthly_revenue != null && goal_monthly_revenue < 0) {
        throw new Error("Meta de receita não pode ser negativa.");
      }
      if (goal_monthly_profit != null && goal_monthly_profit < 0) {
        throw new Error("Meta de lucro não pode ser negativa.");
      }
      const cur = {
        commission_sale_percent: apiNum(row.commission_sale_percent),
        commission_profit_percent: apiNum(row.commission_profit_percent),
        goal_monthly_revenue: apiNum(row.goal_monthly_revenue),
        goal_monthly_profit: apiNum(row.goal_monthly_profit),
      };
      const body: Record<string, number | null> = {};
      if (!sameNum(cur.commission_sale_percent, commission_sale_percent)) {
        body.commission_sale_percent = commission_sale_percent;
      }
      if (!sameNum(cur.commission_profit_percent, commission_profit_percent)) {
        body.commission_profit_percent = commission_profit_percent;
      }
      if (!sameNum(cur.goal_monthly_revenue, goal_monthly_revenue)) {
        body.goal_monthly_revenue = goal_monthly_revenue;
      }
      if (!sameNum(cur.goal_monthly_profit, goal_monthly_profit)) {
        body.goal_monthly_profit = goal_monthly_profit;
      }
      if (Object.keys(body).length === 0) {
        setSaveErr("Nenhuma alteração para guardar.");
        return;
      }
      const r = await apiJson<TenantSalesSettings>("/settings/sales", {
        method: "PATCH",
        token,
        body: JSON.stringify(body),
      });
      setRow(r);
      setSalePct(decimalToInput(r.commission_sale_percent));
      setProfitPct(decimalToInput(r.commission_profit_percent));
      setGoalRev(decimalToInput(r.goal_monthly_revenue));
      setGoalProf(decimalToInput(r.goal_monthly_profit));
    } catch (e) {
      setSaveErr(e instanceof ApiError ? e.message : e instanceof Error ? e.message : "Erro ao guardar.");
    } finally {
      setSaving(false);
    }
  }

  if (me === undefined) {
    return <p className="muted">A carregar…</p>;
  }

  if (!canRead) {
    return (
      <>
        <h2 style={{ marginTop: 0 }}>Metas e comissões</h2>
        <p className="muted">Sem permissão para ver definições de vendas da loja.</p>
        <p>
          <Link to="/settings">← Configurações</Link>
        </p>
      </>
    );
  }

  if (!row && !loadErr) {
    return (
      <>
        <h2 style={{ marginTop: 0 }}>Metas e comissões</h2>
        <p className="muted">A carregar definições…</p>
      </>
    );
  }

  if (!row && loadErr) {
    return (
      <>
        <h2 style={{ marginTop: 0 }}>Metas e comissões</h2>
        <p className="error">{loadErr}</p>
        <p>
          <Link to="/settings">← Configurações</Link>
        </p>
      </>
    );
  }

  if (!row) {
    return null;
  }

  return (
    <>
      <h2 style={{ marginTop: 0 }}>Metas e comissões</h2>
      <p className="muted dashboard-intro">
        <span>Metas mensais e comissões aplicadas ao painel de vendas.</span>
        <HelpTip label="Formato e limpeza de valores">
          <span>
            Metas são valores em reais por mês civil. Comissões são percentagens entre 0 e 100. Campos vazios podem
            significar «sem meta» ou «limpar valor» quando guarda uma alteração — use o botão Guardar só quando o
            conjunto estiver correcto.
          </span>
        </HelpTip>
      </p>

      {row ? (
        <p className="muted" style={{ fontSize: "0.88rem" }}>
          Pré-visualização: meta receita <strong>{formatBRL(row.goal_monthly_revenue)}</strong> · meta lucro{" "}
          <strong>{formatBRL(row.goal_monthly_profit)}</strong>
        </p>
      ) : null}

      {loadErr ? <p className="error">{loadErr}</p> : null}

      {canWrite ? (
        <form onSubmit={(ev) => void onSave(ev)} className="form-stack" style={{ maxWidth: "28rem", marginTop: "1rem" }}>
          <label>
            Meta mensal — receita de vendas (R$)
            <input
              type="text"
              inputMode="decimal"
              value={goalRev}
              onChange={(e) => setGoalRev(e.target.value)}
              placeholder="ex.: 500000"
              autoComplete="off"
            />
          </label>
          <label>
            Meta mensal — lucro (R$)
            <input
              type="text"
              inputMode="decimal"
              value={goalProf}
              onChange={(e) => setGoalProf(e.target.value)}
              placeholder="ex.: 80000"
              autoComplete="off"
            />
          </label>
          <label>
            Comissão % sobre valor de venda
            <input
              type="text"
              inputMode="decimal"
              value={salePct}
              onChange={(e) => setSalePct(e.target.value)}
              placeholder="ex.: 1,5"
              autoComplete="off"
            />
          </label>
          <label>
            Comissão % sobre lucro da venda
            <input
              type="text"
              inputMode="decimal"
              value={profitPct}
              onChange={(e) => setProfitPct(e.target.value)}
              placeholder="ex.: 10"
              autoComplete="off"
            />
          </label>
          {saveErr ? <p className="error">{saveErr}</p> : null}
          <button type="submit" className="btn primary btn-pill" disabled={saving}>
            {saving ? "A guardar…" : "Guardar"}
          </button>
        </form>
      ) : (
        <div className="form-stack" style={{ maxWidth: "28rem", marginTop: "1rem" }}>
          <p>
            <strong>Meta receita:</strong> {formatBRL(row?.goal_monthly_revenue ?? null)}
          </p>
          <p>
            <strong>Meta lucro:</strong> {formatBRL(row?.goal_monthly_profit ?? null)}
          </p>
          <p>
            <strong>Comissão venda:</strong> {row?.commission_sale_percent != null ? `${row.commission_sale_percent} %` : "—"}
          </p>
          <p>
            <strong>Comissão lucro:</strong>{" "}
            {row?.commission_profit_percent != null ? `${row.commission_profit_percent} %` : "—"}
          </p>
          <p className="muted">Apenas quem pode alterar definições da loja pode editar estes valores.</p>
        </div>
      )}

      <p style={{ marginTop: "1.5rem" }}>
        <Link to="/settings">← Visão geral</Link>
      </p>
    </>
  );
}
