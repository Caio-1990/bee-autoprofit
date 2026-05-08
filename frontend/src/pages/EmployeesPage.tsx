import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { EmployeeFormModal } from "../components/EmployeeFormModal";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useAuthMe } from "../hooks/useAuthMe";
import type { EmployeeOut, EmployeeType } from "../types/employee";

export function EmployeesPage() {
  const { token } = useAuth();
  const { me } = useAuthMe();
  const canManage = me?.capabilities?.includes("employees.manage") === true;
  const [rows, setRows] = useState<EmployeeOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [typeFilter, setTypeFilter] = useState<"" | EmployeeType>("");
  const [activeFilter, setActiveFilter] = useState<"" | "true" | "false">("");
  const [search, setSearch] = useState("");
  const [modalOpen, setModalOpen] = useState(false);

  const load = useCallback(async () => {
    if (!token) {
      return;
    }
    setError(null);
    try {
      const q = new URLSearchParams();
      if (typeFilter) {
        q.set("employee_type", typeFilter);
      }
      if (activeFilter) {
        q.set("is_active", activeFilter);
      }
      if (search.trim()) {
        q.set("search", search.trim());
      }
      const qs = q.toString();
      const res = await apiJson<EmployeeOut[]>(`/employees${qs ? `?${qs}` : ""}`, { token });
      setRows(res);
    } catch (e) {
      setRows([]);
      setError(e instanceof ApiError ? e.message : "Erro ao listar funcionários.");
    }
  }, [token, typeFilter, activeFilter, search]);

  useEffect(() => {
    void load();
  }, [load]);

  async function deactivate(id: string) {
    if (!token || !canManage) {
      return;
    }
    if (!window.confirm("Desativar este funcionário? O registo mantém-se para histórico.")) {
      return;
    }
    try {
      await apiJson<EmployeeOut>(`/employees/${id}`, { method: "DELETE", token });
      await load();
    } catch (e) {
      window.alert(e instanceof ApiError ? e.message : "Erro ao desativar.");
    }
  }

  return (
    <div className="page">
      <div className="vehicles-page-header" style={{ alignItems: "flex-start" }}>
        <div>
          <h1>Funcionários</h1>
          <p className="muted" style={{ marginTop: "0.25rem" }}>
            Cadastro separado de utilizadores do sistema; vincule opcionalmente a um user e configure comissões para
            vendedores.
          </p>
        </div>
        {canManage ? (
          <button type="button" className="btn primary btn-pill" onClick={() => setModalOpen(true)}>
            Adicionar funcionário
          </button>
        ) : null}
      </div>
      {error ? <p className="error">{error}</p> : null}

      <div className="toolbar" style={{ marginBottom: "1rem", flexWrap: "wrap", gap: "0.75rem" }}>
        <label>
          Tipo{" "}
          <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value as "" | EmployeeType)}>
            <option value="">Todos</option>
            <option value="vendedor">Vendedor</option>
            <option value="mecanico">Mecânico</option>
            <option value="gerente">Gerente</option>
            <option value="assistente">Assistente</option>
            <option value="outro">Outro</option>
          </select>
        </label>
        <label>
          Estado{" "}
          <select value={activeFilter} onChange={(e) => setActiveFilter(e.target.value as "" | "true" | "false")}>
            <option value="">Todos</option>
            <option value="true">Ativo</option>
            <option value="false">Inativo</option>
          </select>
        </label>
        <label>
          Busca
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar por nome ou CPF"
            autoComplete="off"
            enterKeyHint="search"
            aria-label="Buscar por nome ou CPF"
          />
        </label>
        <button type="button" className="btn btn-pill" onClick={() => void load()}>
          Aplicar filtros
        </button>
      </div>

      {rows === null ? <p className="muted">A carregar…</p> : null}
      {rows && rows.length === 0 ? <p className="muted">Nenhum funcionário encontrado.</p> : null}
      {rows && rows.length > 0 ? (
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Nome</th>
                <th>CPF</th>
                <th>Tipo</th>
                <th>E-mail</th>
                <th>Estado</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>
                    <Link to={`/employees/${r.id}`}>
                      <strong>{r.full_name}</strong>
                    </Link>
                  </td>
                  <td>{r.cpf}</td>
                  <td>{r.employee_type}</td>
                  <td>{r.email ?? "—"}</td>
                  <td>
                    <span className={`state-pill ${r.is_active ? "state-pill--disponivel" : "state-pill--cancelado"}`}>
                      {r.is_active ? "Ativo" : "Inativo"}
                    </span>
                  </td>
                  <td>
                    <Link to={`/employees/${r.id}`} className="btn btn-sm btn-pill">
                      Detalhe
                    </Link>
                    {canManage && r.is_active ? (
                      <button
                        type="button"
                        className="btn btn-sm btn-pill btn-danger-outline"
                        style={{ marginLeft: "0.35rem" }}
                        onClick={() => void deactivate(r.id)}
                      >
                        Desativar
                      </button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {token && canManage ? (
        <EmployeeFormModal
          open={modalOpen}
          onClose={() => setModalOpen(false)}
          token={token}
          me={me}
          employeeId={null}
          onSaved={() => void load()}
        />
      ) : null}
    </div>
  );
}
