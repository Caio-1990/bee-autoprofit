import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import { useRevendamaisImport } from "../hooks/useRevendamaisImport";
import { formatDateTimePtBr } from "../lib/format";
import type { ImportLogOut, RevendamaisConfig } from "../types/integrations";

export function IntegrationsPage() {
  const { token } = useAuth();
  const { me } = useAuthMe();
  const can =
    me?.capabilities?.includes("integrations.manage") === true && me?.tenant_crm_integration_enabled === true;

  const [configLoading, setConfigLoading] = useState(true);
  const [configErr, setConfigErr] = useState<string | null>(null);
  const [xmlUrl, setXmlUrl] = useState("");
  const [enabled, setEnabled] = useState(false);
  const [lastSync, setLastSync] = useState<string | null>(null);

  const [logs, setLogs] = useState<ImportLogOut[] | null>(null);
  const [logsErr, setLogsErr] = useState<string | null>(null);

  const [saveMsg, setSaveMsg] = useState<string | null>(null);
  const [saveErr, setSaveErr] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);

  const loadLogs = useCallback(async () => {
    if (!token || !can) {
      return;
    }
    setLogsErr(null);
    try {
      const list = await apiJson<ImportLogOut[]>("/integrations/import-logs?limit=50", { token });
      setLogs(list);
    } catch (e) {
      setLogs(null);
      setLogsErr(e instanceof ApiError ? e.message : "Erro ao carregar histórico.");
    }
  }, [token, can]);

  const loadConfig = useCallback(async () => {
    if (!token || !can) {
      return;
    }
    setConfigLoading(true);
    setConfigErr(null);
    try {
      const c = await apiJson<RevendamaisConfig>("/integrations/revendamais/config", { token });
      setXmlUrl(c.xml_url);
      setEnabled(c.enabled);
      setLastSync(c.last_sync_at);
    } catch (e) {
      setConfigErr(e instanceof ApiError ? e.message : "Erro ao carregar configuração.");
    } finally {
      setConfigLoading(false);
    }
  }, [token, can]);

  useEffect(() => {
    if (!token) {
      return;
    }
    if (!can) {
      setConfigLoading(false);
      return;
    }
    void loadConfig();
    void loadLogs();
  }, [token, can, loadConfig, loadLogs]);

  const { busy: importBusy, message: importMsg, error: importErr, run: runImport, clearFeedback } =
    useRevendamaisImport(token, async () => {
      await loadConfig();
      await loadLogs();
    });

  async function saveConfig(opts: { testFetch: boolean }) {
    if (!token || !can) {
      return;
    }
    setSaveMsg(null);
    setSaveErr(null);
    setSaving(true);
    try {
      const c = await apiJson<RevendamaisConfig>("/integrations/revendamais/config", {
        method: "POST",
        token,
        body: JSON.stringify({
          xml_url: xmlUrl.trim(),
          enabled,
          test_fetch: opts.testFetch,
        }),
      });
      setXmlUrl(c.xml_url);
      setEnabled(c.enabled);
      setLastSync(c.last_sync_at);
      setSaveMsg(opts.testFetch ? "Configuração guardada e XML validado." : "Configuração guardada.");
      await loadLogs();
    } catch (e) {
      setSaveErr(e instanceof ApiError ? e.message : "Não foi possível guardar.");
    } finally {
      setSaving(false);
    }
  }

  async function testXmlOnly() {
    if (!token || !can) {
      return;
    }
    setSaveErr(null);
    setSaveMsg(null);
    setTesting(true);
    try {
      const r = await apiJson<{ ok: boolean; vehicles_in_xml: number }>(
        "/integrations/revendamais/test-xml",
        {
          method: "POST",
          token,
          body: JSON.stringify({ xml_url: xmlUrl.trim() }),
        },
      );
      setSaveMsg(`Ligação OK — ${r.vehicles_in_xml} veículo(s) no XML.`);
    } catch (e) {
      setSaveErr(e instanceof ApiError ? e.message : "Teste falhou.");
    } finally {
      setTesting(false);
    }
  }

  if (me === undefined) {
    return <p className="muted">A carregar…</p>;
  }

  if (!can) {
    return (
      <>
        <p className="muted">Apenas administradores da loja podem gerir integrações.</p>
        <p>
          <Link to="/settings">← Configurações</Link>
        </p>
      </>
    );
  }

  if (configLoading) {
    return <p className="muted">A carregar…</p>;
  }

  return (
    <div className="page integrations-page">
      <p className="back-row">
        <Link to="/settings">← Configurações</Link>
      </p>
      <h1 style={{ marginTop: 0 }}>Integrações</h1>

      <section className="detail-section" style={{ maxWidth: "40rem" }}>
        <h2>CRM Revendamais</h2>
        <p className="muted" style={{ marginTop: 0 }}>
          Cole a URL completa do XML fornecida pelo Revendamais. A sincronização automática corre todos os dias
          às 06:00 (horário de São Paulo), se estiver ativa.
        </p>
        {configErr ? <p className="error">{configErr}</p> : null}
        <p style={{ margin: "0.75rem 0" }}>
          <span className="muted">Estado:</span>{" "}
          <strong>{enabled ? "● Ativo" : "○ Inativo"}</strong>
        </p>
        <label style={{ display: "block", marginBottom: "0.75rem" }}>
          <span className="muted" style={{ display: "block", marginBottom: "0.35rem" }}>
            URL do XML
          </span>
          <input
            type="url"
            value={xmlUrl}
            onChange={(e) => setXmlUrl(e.target.value)}
            placeholder="https://app.revendamais.com.br/.../ficheiro.xml"
            style={{ width: "100%", boxSizing: "border-box" }}
            autoComplete="off"
          />
        </label>
        <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "1rem" }}>
          <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />
          <span>Sincronização automática diária</span>
        </label>
        <p className="muted" style={{ margin: "0 0 1rem", fontSize: "0.9rem" }}>
          Última importação concluída: {formatDateTimePtBr(lastSync)}
        </p>
        {saveErr ? <p className="error">{saveErr}</p> : null}
        {saveMsg ? <p className="muted">{saveMsg}</p> : null}
        {importErr ? <p className="error">{importErr}</p> : null}
        {importMsg ? <p className="muted">{importMsg}</p> : null}
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
          <button
            type="button"
            className="btn primary btn-pill"
            disabled={saving || testing}
            onClick={() => void saveConfig({ testFetch: false })}
          >
            {saving ? "A guardar…" : "Guardar configuração"}
          </button>
          <button
            type="button"
            className="btn btn-pill"
            disabled={saving || testing || !xmlUrl.trim()}
            onClick={() => void saveConfig({ testFetch: true })}
          >
            {saving ? "A validar…" : "Guardar e validar XML"}
          </button>
          <button
            type="button"
            className="btn btn-pill"
            disabled={testing || !xmlUrl.trim()}
            onClick={() => void testXmlOnly()}
          >
            {testing ? "A testar…" : "Testar ligação"}
          </button>
          <button
            type="button"
            className="btn btn-pill"
            disabled={importBusy || !xmlUrl.trim()}
            onClick={() => {
              if (!window.confirm("Iniciar sincronização com o Revendamais agora?")) {
                return;
              }
              clearFeedback();
              void runImport();
            }}
          >
            {importBusy ? "A sincronizar…" : "Importar agora"}
          </button>
        </div>
      </section>

      <section className="detail-section" style={{ marginTop: "2rem" }}>
        <h2>Histórico de importações</h2>
        {logsErr ? <p className="error">{logsErr}</p> : null}
        {logs === null && !logsErr ? <p className="muted">A carregar…</p> : null}
        {logs && logs.length === 0 ? <p className="muted">Ainda não há registos.</p> : null}
        {logs && logs.length > 0 ? (
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Início</th>
                  <th>Origem</th>
                  <th>Estado</th>
                  <th>Resultado</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((log) => (
                  <tr key={log.id}>
                    <td>{formatDateTimePtBr(log.started_at)}</td>
                    <td>{log.triggered_by === "scheduled" ? "Automática" : "Manual"}</td>
                    <td>{log.status}</td>
                    <td>
                      {log.status === "completed"
                        ? `${log.vehicles_created} criados · ${log.vehicles_updated} atualizados · ${log.vehicles_skipped} ignorados`
                        : log.status === "failed"
                          ? log.error_message || "Erro"
                          : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </section>
    </div>
  );
}
