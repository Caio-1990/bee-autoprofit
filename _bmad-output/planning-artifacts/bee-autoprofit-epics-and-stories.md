---
title: Épicos e Histórias — Bee AutoProfit
version: 1.16
date: 2026-05-06
prd_ref: ./bee-autoprofit-prd.md
architecture_ref: ./bee-autoprofit-architecture.md
stepsCompleted: [synthetic-01, prd-sync-2026-04-21-caixa, prd-sync-2026-04-22-pwa, prd-sync-2026-04-22-rateio-g, prd-sync-2026-04-22-simulator-i, prd-sync-2026-05-04-superadmin-onboarding]
status: draft
---

# Épicos e histórias de utilizador — Bee AutoProfit

Derivado do PRD e da arquitetura. Ordem sugerida de entrega: fundação → veículos → finanças (lançamentos, relatórios, **caixa do dia**) → rateio → vendas/comissões → simulador/FIPE → dashboard → admin avançado → integrações CRM → hardening técnico.

---

## Épico A — Fundação técnica e tenancy

**Objetivo:** repositório, API base, PostgreSQL, multi-tenant com RLS, configuração por ambiente.

### A1 — Monorepo / backend inicial
- **Como** desenvolvedor, **quero** um projeto FastAPI com estrutura em camadas e healthcheck, **para** evoluir com consistência.
- **Critérios de aceitação:** `/health` responde 200; lint/format definidos; variáveis de ambiente documentadas em README do serviço.
- **Estado:** **implementado** — `bee_autoprofit.main:app`, routers em `api/`; `GET /health` e `GET /ready` (`health.py`); **Ruff** em `pyproject.toml`; `backend/README.md` com env e Alembic.

### A2 — Migrações e conexão PostgreSQL
- **Como** desenvolvedor, **quero** Alembic configurado, **para** versionar o esquema.
- **Critérios de aceitação:** migração inicial aplica; comando de upgrade/downgrade documentado.
- **Estado:** **implementado** — `backend/alembic/` com cadeia de revisões até head actual; `env.py` com URL síncrona (`psycopg`); comandos documentados no README.

### A3 — Tenant e sessão RLS
- **Como** sistema, **quero** `tenant_id` em tabelas de negócio e `SET LOCAL` de contexto por request, **para** isolar dados.
- **Critérios de aceitação:** política RLS de exemplo coberta por teste de integração; request sem tenant rejeitado.
- **Estado:** **implementado** — `get_db_with_tenant` em `deps.py` com `set_config('app.current_tenant_id', …, true)`; migrações com `ENABLE ROW LEVEL SECURITY` nas tabelas de negócio; rotas sensíveis dependem de JWT + tenant do utilizador (sem contexto de loja ⇒ não há `SET LOCAL` útil — 401/403). **Débito opcional:** teste de integração dedicado que asserte isolamento RLS entre dois `tenant_id` (não encontrado em `tests/` com grep a RLS).

---

## Épico B — Identidade, JWT e recuperação de senha

**Objetivo:** login, cadastro (fluxo definido: convite vs self-signup por decisão de produto), JWT, reset por e-mail.

### B1 — Registo e autenticação JWT
- **Como** utilizador, **quero** iniciar sessão com e-mail e palavra-passe, **para** aceder à minha loja.
- **Critérios de aceitação:** emissão de token; refresh opcional documentado; palavras-passe hasheadas (argon2/bcrypt).
- **Estado:** **implementado** — `POST /auth/login`, `POST /auth/register` (criação de loja + primeiro admin; validação contra convite quando `REGISTRATION_REQUIRES_INVITE`), `GET /auth/registration-status`, `GET /auth/me` (incl. `capabilities`); JWT em `infrastructure/security.py` (**argon2** via passlib); **refresh** não implementado — documentado em `backend/README.md` (Bearer só access token). **Tenant** com **CNPJ** único (`tenants.cnpj`); validação em `domain/cnpj.py`.

### B2 — Esqueci minha senha
- **Como** utilizador, **quero** pedir reset por e-mail, **para** recuperar acesso.
- **Critérios de aceitação:** token de reset com expiração; SMTP configurável por env.
- **Estado:** **implementado** — `POST /auth/forgot-password`, `POST /auth/reset-password`; tabela `password_reset_tokens`; expiração `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES`; envio real por **Resend** (`RESEND_API_KEY`) com fallback por **SMTP** (`SMTP_*` + `MAIL_FROM`) em `auth_service`; URL pública via `PUBLIC_APP_URL`.

### B3 — Modelo de utilizador ligado ao tenant
- **Como** admin, **quero** que cada utilizador pertença a uma organização, **para** multi-tenant correto.
- **Critérios de aceitação:** utilizador criado com `tenant_id`; listagens filtradas pelo tenant da sessão.
- **Estado:** **implementado** — modelo `User` com `tenant_id`; `get_db_with_tenant` + RLS nas tabelas de negócio; serviços/listagens usam `current.tenant_id` / sessão com tenant.

### B4 — Superadmin: convite para nova loja (onboarding)
- **Como** operador da plataforma com permissão de superadmin, **quero** emitir um convite com nome da loja, CNPJ e e-mail do futuro admin, **para** o cliente completar o registo com um link seguro após contrato.
- **Critérios de aceitação:** só utilizadores com `superadmin.manage` podem chamar o endpoint; token persistido como hash; convite associado a e-mail e CNPJ; não permitir duplicar CNPJ ou e-mail já registado; consumo único no registo (`used_at`); opcional reforço com header partilhado (`SUPERADMIN_SECRET`).
- **Estado:** **implementado** — `POST /superadmin/registration-invites`, `require_superadmin_user` + `verify_superadmin_secret`; modelo `RegistrationInvite` com `tenant_name` / `tenant_cnpj`; UI `SuperadminInvitesPage`; testes `tests/test_registration_invites_api.py`; migração **`20260504_0018`**.

---

## Épico C — RBAC e âmbito de dados

**Objetivo:** perfis (Admin, Vendedor, Gerente, Assistente), capabilities, admin configura âmbito (ex.: vendedor vê todos vs atribuídos).

### C1 — Perfis e permissões base
- **Como** admin, **quero** atribuir perfil a utilizadores, **para** controlar o acesso.
- **Critérios de aceitação:** matriz mínima aplicada na API; negação explícita testada.
- **Estado:** **implementado** — `domain/capabilities.py` (`ROLE_DEFAULT_CAPABILITIES`, `effective_capabilities`, `has_capability`); rotas com `require_capability` / `require_capabilities`; `PATCH /users/{id}` para `role` e `permission_overrides`; testes `tests/test_rbac_capabilities.py`.

### C2 — Âmbito de veículos por utilizador
- **Como** admin, **quero** definir se o vendedor vê todos os veículos ou só os atribuídos, **para** alinhar à operação.
- **Critérios de aceitação:** filtros nas listagens; testes para ambos os modos.
- **Estado:** **implementado** — `vehicle_scope` `all` | `assigned` no modelo `User`; `vehicle_service.list_vehicles` / `get_vehicle_for_user` filtram por `assigned_user_id`; mesmo padrão em serviços que agregam por veículo (ex. rentabilidade, CMV onde aplicável). **Débito opcional:** teste de integração dedicado só para listagem `assigned` vs `all`.

### C3 — UI de checklist de funcionalidades (faseada)
- **Como** admin, **quero** ajustar permissões por funcionalidade, **para** granularidade.
- **Critérios de aceitação:** alterações persistidas; efeito nas rotas correspondentes.
- **Estado:** **implementado** — **API:** `GET/POST/PATCH /users` devolve `UserOut` com `capabilities` (efectivas); `permission_overrides` em `UserCreate` / `UserUpdate` e convites (`/team/invite`). **SPA:** `GET /users` + `PATCH /users/{id}` em `/team/users` (`TeamUsersPage`): tabela, perfil, âmbito de veículos e checklist alinhada ao mapa de perfis; `users.read` para ver, `users.manage` para editar; navegação «Equipa» / «Convidar equipa» no shell.

---

## Épico D — Veículos e máquina de estados

**Objetivo:** CRUD veículo, transições válidas, histórico, `stock_start`, motivos em `em_preparacao`.

### D1 — Cadastro de veículo em rascunho
- **Como** utilizador autorizado, **quero** registar um veículo em `rascunho`, **para** iniciar o pipeline.
- **Critérios de aceitação:** campos base (modelo, ano, placa, etc. conforme PRD); sem participação em rateio/KPI de estoque enquanto em rascunho.
- **Estado:** **implementado** — `create_vehicle` com `state=rascunho`, `stock_start_at=None`; campos marca/modelo/ano/placa/compra/FIPE/opcionais; **rateio** (`eligible_days_in_month`) devolve 0 dias até existir `stock_start_at` (primeira saída de rascunho); UI `VehiclesPage` + ficha `VehicleDetailPage`.

### D2 — Transições de estado com validação
- **Como** utilizador autorizado, **quero** mudar o estado segundo a tabela do PRD, **para** refletir a operação.
- **Critérios de aceitação:** transições inválidas retornam erro claro; venda bloqueada fora de `disponivel`.
- **Estado:** **implementado** — `domain/vehicle_state.py` (`ALLOWED_TRANSITIONS`, `is_transition_allowed`, motivo obrigatório para `em_preparacao`); `transition_vehicle`; venda em `sale_service.close_sale` só `disponivel`; testes `tests/test_vehicle_fsm.py`.

### D3 — Histórico append-only e `stock_start`
- **Como** sistema, **quero** registar cada transição com timestamp e motivos obrigatórios quando aplicável, **para** KPIs e auditoria.
- **Critérios de aceitação:** `stock_start` na primeira saída de `rascunho`; histórico imutável.
- **Estado:** **implementado** — linhas `vehicle_state_transitions` em cada transição; `stock_start_at` definido na primeira saída para `em_preparacao` ou `disponivel`; sem API de edição do histórico.

### D4 — KPIs temporais no backend
- **Como** gestor, **quero** tempos de preparação, disponível e total em estoque, **para** analisar eficiência.
- **Critérios de aceitação:** cálculos conforme PRD; cancelados excluídos das médias operacionais onde definido.
- **Estado:** **implementado** — `application/vehicle_kpis.py` (`compute_vehicle_temporal_metrics`, `aggregate_tenant_kpis`); cancelados com `excluded_from_operational_averages`; bloco `vehicle_kpis` em `GET /dashboard/overview`; testes `tests/test_vehicle_kpis.py`.

---

## Épico E — Lançamentos financeiros (competência e caixa)

**Objetivo:** lançamentos com `data_competencia` e `data_pagamento`, tipos, status, vínculo a veículo.

### E1 — CRUD de lançamentos com regras mínimas
- **Como** utilizador autorizado, **quero** lançar receitas e despesas com ambas as datas, **para** conciliar caixa e competência.
- **Critérios de aceitação:** validações de consistência; referência a veículo quando aplicável.
- **Estado:** **implementado** — `GET/POST/PATCH` `/finance/entries` (e parcelado/recorrente); `domain/finance.py` (`validate_financial_entry_rules`); vínculo opcional a veículo e categorias CMV; `FinancePage` para criar/editar/listar.

### E2 — Relatórios por modo (caixa vs competência)
- **Como** gestor, **quero** alternar o modo nos relatórios, **para** ver o impacto económico vs fluxo.
- **Critérios de aceitação:** mesmo conjunto de dados filtrado por campo correto; rótulos explícitos na UI.
- **Estado:** **implementado** — `GET /finance/reports/summary?mode=caixa|competencia` (`finance_service.report_summary`); resposta com `mode_label`; **FinancePage**: selector «Competência / Caixa», intervalo de datas e totais (receitas, despesas, saldo, nº lançamentos).

### E3 — Sessão de caixa do dia (abertura, fecho, histórico)
- **Como** operador da loja, **quero** abrir e fechar o caixa por dia civil com saldos inicial e de conferência e notas, **para** alinhar numerário ao movimento de lançamentos quitados.
- **Critérios de aceitação:** uma sessão por `business_date`; estados aberto/fechado; saldo esperado de fecho e diferença de conferência quando fechado; lista das últimas sessões com atalho para mudar o dia analisado; API alinhada ao PRD §7.5.
- **Estado:** **implementado** (backend: `cash_day_service`, rotas em `finance`; frontend: secção «Caixa do dia» em `FinancePage`).

### E4 — Conferência do caixa (lançamentos da data e impressão)
- **Como** gestor, **quero** ver todos os lançamentos quitados cuja `data_pagamento` entra no dia do caixa (com datas de competência e pagamento) e imprimir o bloco do caixa, **para** arquivo e auditoria operacional.
- **Critérios de aceitação:** tabela detalhada; somatório receitas/despesas/saldo na lista; secção preparada para impressão; confirmação explícita se o saldo de fecho divergir do esperado acima de limiar definido; recarga da lista após mudanças no dia.
- **Estado:** **implementado** (mesma UI/API que E3).

---

## Épico F — Custos diretos do veículo (CMV)

**Objetivo:** custos de compra, peças, documentação, transporte, etc., vinculados ao veículo.

### F1 — Lançamentos de custo no veículo
- **Como** operacional, **quero** associar custos ao veículo, **para** compor o CMV.
- **Critérios de aceitação:** totais por veículo disponíveis na API; categorias configuráveis mínimas.
- **Estado:** **implementado** — lançamentos com `vehicle_id` + categoria CMV; `GET /vehicles/{id}/cmv-summary`; categorias `/finance/vehicle-cost-categories`; UI em `FinancePage` e resumo CMV na ficha (`VehicleDetailPage`). Rastreio BMAD: `implementation-artifacts/f-1-lancamentos-de-custo-no-veiculo.md`.

---

## Épico G — Custos da loja e rateio mensal

**Objetivo:** custos fixos/variáveis, retroativos, rateio proporcional aos dias em estoque no mês.

### G1 — Lançamentos de custos da loja
- **Como** admin, **quero** registar e corrigir custos da loja (incluindo retroativos), **para** manter a base correta.
- **Critérios de aceitação:** edição gera trilho auditável (quem/quando) ou versão simples documentada.
- **Estado:** **implementado** na API + **UI** — lançamento em `FinancePage` (despesa sem veículo); opção «fora do rateio»; na tabela do mês, **checkbox** em despesas da loja para incluir/excluir do total do rateio (PATCH). Trilho `updated_by` / `updated_at` no backend.

### G2 — Job de rateio mensal
- **Como** sistema, **quero** distribuir custos pelos veículos elegíveis no mês, **para** custo carregado por veículo.
- **Critérios de aceitação:** apenas não vendidos com `stock_start`; bloqueado em preparação incluído; reproduzível após correções.
- **Estado:** **implementado** — `POST/GET /finance/allocations/...` + secção **Rateio mensal** em `FinancePage` (mês = selector do ecrã; executar/reexecutar; tabela por veículo com ligação ao detalhe).

---

## Épico H — Venda, comissão, metas e estorno

**Objetivo:** registo de venda a partir de `disponivel`, comissão configurável, metas; estornos como lançamentos vinculados.

### H1 — Fecho de venda
- **Como** vendedor, **quero** registar a venda de um veículo `disponivel`, **para** concluir o ciclo operacional.
- **Critérios de aceitação:** estado `vendido` terminal; lançamentos de receita gerados conforme modelo; competência da venda aplicada.
- **Estado:** **implementado** — `sale_service.close_sale` (só `disponivel` → `vendido`, `Sale` + receita `receita_venda` com `sale_competence_date`, parcelamento opcional); `POST`/`GET` `/vehicles/{id}/sale`; **ficha** `VehicleDetailPage` (veículo disponível): formulário de fecho (total, competência, status da receita, data de pagamento, parcelas).

### H2 — Comissão e metas
- **Como** admin, **quero** configurar comissão (% venda, % lucro) e metas (receita, lucro, etc.), **para** acompanhar desempenho.
- **Critérios de aceitação:** cálculos documentados; dashboard ou relatório mínimo.
- **Estado:** **implementado** — modelo `tenant_sales_settings` + migração `20250425_0008`; `GET`/`PATCH` `/settings/sales` (capabilities `SETTINGS_READ` / `SETTINGS_WRITE`); ao fechar venda (`close_sale`), despesas `comissao_pct_venda` / `comissao_pct_lucro` quando os % estão definidos; `sales_metrics` expõe totais de comissão e metas do mês; **Dashboard** (`DashboardPage`, bloco `sales_calendar`) mostra vendas, comissões e metas. **Nota:** não existe ainda ecrã React dedicado “Definições de vendas”; admins podem usar API (Bruno, curl, etc.) ou evoluir com página de definições.

### H3 — Estorno financeiro sem mudar estado
- **Como** financeiro, **quero** registar estorno/devolução vinculado à venda, **para** corrigir o resultado sem alterar `vendido`.
- **Critérios de aceitação:** indicador derivado de lançamentos; sem flag isolada `is_estornado`.
- **Estado:** **implementado** — `GET /vehicles/{id}/sale`, `GET/POST` financeiro de venda/estorno; **ficha** `VehicleDetailPage` (estado Vendido): tabela de lançamentos, aviso de estornos, KPIs, formulário de estorno; utilizador sem permissão de finanças vê resumo mínimo da venda (403 no detalhe completo).

---

## Épico I — Simulador de compra

**Objetivo:** simular compra + custos estimados + preço de venda; saída de lucro/margem/viabilidade.

### I1 — Simulador stateless na API
- **Como** vendedor, **quero** simular antes de comprar, **para** decidir com números.
- **Critérios de aceitação:** inputs/outputs alinhados ao PRD; não persiste veículo automaticamente.
- **Estado:** **implementado** — `POST /simulator/purchase` + ecrã **`SimulatorPage`** (rota `/simulator`); comparação FIPE opcional (preço manual ou resolução por `fipe_codigo` como no backend); indicadores de viabilidade, margem, ROI, delta FIPE.

---

## Épico J — FIPE (BrasilAPI ou similar)

**Objetivo:** `fipe_service`, cache, fallback manual, uso em cadastro, dashboard e simulador.

### J1 — Consulta com cache e erro tratado
- **Como** utilizador, **quero** consultar referência FIPE por marca/modelo/ano, **para** apoiar preço.
- **Critérios de aceitação:** cache; modo manual se API indisponível; override manual no cadastro.
- **Estado:** **implementado** — rotas `GET /fipe/*` com `fipe_brasilapi_cached` + `FipeApiCache` (TTL `FIPE_CACHE_TTL_SECONDS`, `no_cache` opcional); `fipe_dispatch` (Parallelum vs BrasilAPI); erros → `HTTPException` com detalhe; **ficha** `VehicleDetailPage` (assistente FIPE: tabelas, marcas, modelos, variantes/preço) e campos manuais `reference_fipe_price` / `fipe_codigo` / mês quando a API falha ou para override.

### J2 — Indicadores comparativos no dashboard
- **Como** gestor, **quero** comparar compra/venda com FIPE, **para** ver oportunidades.
- **Critérios de aceitação:** cópias de UI claras; FIPE nunca única fonte de decisão crítica.
- **Estado:** **implementado** — tabela de rentabilidade do **Dashboard** (`/dashboard/vehicle-profitability` + colunas no ecrã): ref. FIPE e mês da ficha, Δ venda, % sobre ref., rótulo “abaixo/acima/alinhado”; nota de política PRD; **não** reconsulta API FIPE (usa só dados persistidos no veículo).

---

## Épico K — Dashboard e relatórios operacionais

**Objetivo:** rentabilidade por veículo, rankings, tempo em stock, fluxo, metas, toggle caixa/competência.

### K1 — Dashboard principal
- **Como** gestor, **quero** ver KPIs principais num único ecrã, **para** acompanhar a loja.
- **Critérios de aceitação:** coerência com backend; modo caixa/competência explícito.
- **Estado:** **implementado** — `GET /dashboard/overview` (existente) + `GET /dashboard/vehicle-profitability` (tabela de vendas no mês, lucro bruto, margem, tempo em stock, ordenação; competência de venda); ecrã **Dashboard** com bloco de rentabilidade, nota de CMV e **indicadores FIPE (J2)** quando a ficha do veículo tem referência.

---

## Épico L — Frontend shell e UX

**Objetivo:** layout responsivo, navegação, tema claro/escuro, autenticação no cliente.

### L1 — Shell autenticado e tema
- **Como** utilizador, **quero** tema claro/escuro e navegação clara, **para** usar no dia a dia.
- **Critérios de aceitação:** persistência da preferência de tema; rotas protegidas.
- **Estado:** **implementado** (`AppLayout`, `ThemeContext`, `ProtectedRoute`).

### L2 — PWA / instalação via browser (opcional)
- **Como** utilizador mobile, **quero** instalar o app pelo navegador, **para** acesso rápido.
- **Critérios de aceitação:** manifest e service worker mínimos (se adotado).
- **Estado:** **implementado** — `public/manifest.webmanifest` com ícones `any` (180/192/512) e `maskable` (192/512), `public/sw.js` (rede, sem cache offline de assets), `registerServiceWorker.ts` (só `PROD`), `PwaInstallButton` no header e script `frontend/scripts/generate-pwa-icons.mjs` para regenerar ícones.

---

## Épico M — Integrações (preparação)

**Objetivo:** ports sem implementação concreta.

### M1 — Stubs de adapters
- **Como** desenvolvedor, **quero** interfaces de CRM/WhatsApp, **para** evoluir sem refator massiva.
- **Critérios de aceitação:** compilação e injeção de no-op.
- **Estado:** **implementado** — `domain/ports/crm.py` e `domain/ports/whatsapp.py` (Protocolos); `NoopCrmPort` / `NoopWhatsAppPort` em `infrastructure/integrations/noop_adapters.py`; injectados em `main.py` (`app.state.crm_port`, `app.state.whatsapp_port`); `get_crm_port` / `get_whatsapp_port` em `deps.py`; `GET /integrations/status`; testes `tests/test_integrations_m1.py`.

---

## Épico O — Múltiplos caixas por conta bancária

**Objetivo:** suportar mais do que um caixa operacional por loja, por conta bancária.

- **Estado:** **done** — migração `20260506_0021_multiple_cash_registers`, modelos e rotas de caixa; UI em `FinancePage` alinhada a gestão por registo/carteira.

---

## Épico P — Valor de venda planejado no veículo

**Objetivo:** campo opcional `planned_sale_price` no cadastro do veículo para planeamento de preço antes da venda (margem esperada, valor de stock planejado, comparável à FIPE).

- **Estado:** **done** — coluna `planned_sale_price` (nullable), schemas/API CRUD, UI em listagem (`VehiclesPage`), criação, ficha (`VehicleDetailPage`, comparação com valor real quando vendido), testes `tests/test_vehicle_planned_sale_price.py`, migração `20260506_0022_vehicle_planned_sale_price.py`.

---

## Épico Q — Valor de estoque e comparativo FIPE

**Objetivo:** totais de valor de stock (não vendido): preço planejado ou custo como fallback vs soma das referências FIPE; painel no dashboard e detalhe por veículo.

- **Estado:** **done** — `GET /dashboard/inventory-value` (capability `dashboard.view`), agregação em `application/dashboard_service.py`, schemas `InventoryValueSummaryOut`, card + modal `InventoryValueModal` e hook `useInventoryValue` no `DashboardPage`, testes `tests/test_dashboard_inventory_value.py`.

---

## Épico R — Cadastro de funcionários (separado de utilizadores)

**Objetivo:** cadastrar funcionários da loja (vendedores, mecânicos, etc.) com ou sem login no sistema; comissão e meta por vendedor; vínculo opcional a `users`; integração no fecho de venda para o Épico S (comissões por funcionário).

- **Estado:** **done** — migração `20260506_0023_employees_and_salesperson_config.py` (`employees`, `salesperson_config`, `sales.employee_id`, RLS, índices, CPF único por tenant); `domain/cpf.py`, `application/employee_service.py`, rotas `/employees` e sub-rotas (`salespeople`, `mechanics`, config de vendedor); capabilities `employees.read` / `employees.manage`; `VehicleDetailPage` com vendedor responsável e `seller_employee_id` no fecho; páginas `EmployeesPage` / `EmployeeDetailPage`, `EmployeeFormModal`; testes `tests/test_cpf.py`, `tests/test_employee_schema.py`, RBAC actualizado em `tests/test_rbac_capabilities.py`.

---

## Épico S — Comissões avançadas com metas

**Objetivo:** calcular comissões por vendedor no fecho da venda (percentual, fixo, híbrido) com snapshot da config; acompanhar metas e pagamentos; relatórios de performance.

- **Estado:** **done** — vínculo `sales.employee_id` (já do Épico R); tabela `commission_entries` + RLS (`20260507_0024_commission_entries.py`); `application/commission_service.py`, `domain/salesperson_commission_calc.py`, cancelamento automático da comissão pendente quando a receita da venda é integralmente estornada; rotas `/commissions`, `/reports/commissions`, `/reports/sales-performance`, `GET /employees/{id}/performance`; capabilities `commissions.view`, `commissions.manage`, `reports.view`; UI `CommissionsPage`, `SalesPerformancePage`, secções no `EmployeeDetailPage`, menu lateral; testes `tests/test_salesperson_commission_calc.py`, RBAC em `tests/test_rbac_capabilities.py`.

---

## Épico T — Integração CRM RevendaMais (importação XML)

**Objetivo:** integrar importação de stock via XML RevendaMais com processamento assíncrono e visibilidade operacional do estado.

- **Estado:** **done** — parser e normalização RevendaMais (`domain/revendamais_xml.py`), serviço de importação (`application/crm_import_service.py`), rotas de integração em `/integrations`, configuração dedicada (`config.py`), processamento assíncrono no worker, e cobertura inicial de testes (`tests/test_revendamais_parser.py`).

---

## Épico U — Hardening e tempo-real da importação RevendaMais

**Objetivo:** reduzir custo operacional da monitorização e reforçar segurança do processamento XML sem reabrir o escopo funcional do Épico T.

### U1 — Backend: endpoint WebSocket autenticado por tenant
- **Como** frontend autenticado, **quero** abrir um canal WebSocket de status por tenant, **para** receber notificações sem polling.
- **Critérios de aceitação:** rota `ws/import-status` autenticada; rejeição clara para token inválido/expirado; conexão associada ao `tenant_id` do utilizador; encerramento limpo em disconnect.
- **Estado:** **done** — endpoint `/ws/import-status?token=JWT` implementado em `api/routes/websocket.py`, autenticação WebSocket por `get_current_user_ws()` e associação da conexão ao `tenant_id` do utilizador.

### U2 — Backend: manager de conexões + listener Redis Pub/Sub
- **Como** API, **quero** manter conexões WebSocket por tenant e difundir eventos do Redis, **para** entregar notificações em tempo real apenas aos clientes corretos.
- **Critérios de aceitação:** manager singleton por processo; subscribe no canal `import_events`; payload normalizado (`log_id`, `status`, contadores, erro); limpeza de conexões mortas; logs operacionais mínimos.
- **Estado:** **done** — `websocket/manager.py` mantém conexões por `tenant_id`, escuta Redis Pub/Sub no canal `import_events`, normaliza payloads aninhados (`type: import_status_update`, `data.importLogId`, contadores e erro) e faz broadcast apenas para clientes do tenant correspondente.

### U3 — Worker: publicação de eventos de importação
- **Como** worker de importação, **quero** publicar eventos `completed` e `failed` no Redis, **para** notificar o frontend imediatamente ao final do processamento.
- **Critérios de aceitação:** publicação com `tenant_id` e `log_id`; envio de métricas (`vehicles_created/updated`) em sucesso; envio de erro truncado em falha; sem interromper fluxo principal se Redis estiver indisponível (log + fallback para consulta manual).
- **Estado:** **done** — `worker.py` publica via `ctx["redis"].publish("import_events", mensagem_json)` eventos `running`, `completed` e `failed`; `crm_import_service.py` aceita `progress_callback` e dispara progresso a cada 25 veículos; `completed` é publicado após commit da importação com logs explícitos de Pub/Sub.

### U4 — Frontend: troca de polling por hook WebSocket
- **Como** utilizador, **quero** ver o resultado da importação assim que ela termina, **para** reduzir espera e recargas desnecessárias.
- **Critérios de aceitação:** novo hook dedicado (`useImportWebSocket` ou equivalente); remoção do polling periódico de status; invalidação de queries relevantes ao receber evento; reconexão/erro com comportamento degradado previsível.
- **Estado:** **done** — `useImportWebSocket.ts` conecta ao WebSocket, filtra eventos por `data.importLogId`, desempacota payload aninhado e entrega eventos finais ao `useRevendamaisImport.ts`; o fluxo de importação desliga loading em `completed`/`failed`, mantém `running` como estado em andamento e deixou de depender de polling HTTP.

### U5 — Segurança: hardening de parser XML com `defusedxml`
- **Como** plataforma, **quero** parse seguro de XML RevendaMais, **para** bloquear XXE, expansão de entidades e vetores de DoS.
- **Critérios de aceitação:** migração de parser para `defusedxml`; bloqueio explícito de XML inseguro; limites de tamanho de ficheiro e quantidade de anúncios; sanitização básica de campos textuais.
- **Estado:** **done** — `domain/revendamais_xml.py` usa `defusedxml`, define `MAX_XML_SIZE_BYTES`, `MAX_VEHICLES_PER_IMPORT`, `MAX_STRING_FIELD_LENGTH`, lança `XMLSecurityError`, valida raiz conhecida (`ADS` ou `Veiculos`) e sanitiza campos textuais antes de montar os veículos.

### U6 — QA: testes de segurança e regressão de importação
- **Como** equipa técnica, **quero** cobertura automatizada de ataques XML e de XML válido, **para** evitar regressões em segurança e comportamento funcional.
- **Critérios de aceitação:** testes para XXE, Billion Laughs e limite de tamanho/cardinalidade; teste de XML válido mantendo parsing esperado; suite integrada em `pytest`.
- **Estado:** **done** — `tests/security/test_xxe_protection.py` cobre XXE local/SSRF, entidades inline, Billion Laughs, XML bomb, limite de veículos, sanitização, XML malformado, raiz inválida e regressão para formatos `ADS/AD` e `Veiculos/Veiculo`; regressão existente em `tests/test_revendamais_parser.py` permanece verde.

---

## Mapa de dependências (resumo)

```
A → B → C
A → D → F → H → K
E (+ E3/E4 caixa do dia) → G → K
D + E → G
H + J → K
I → (independente, usa dados opcionais de J)
M → último
T → U
```

---

## Épico N — Edição de lançamentos e séries (auditoria)

**Objetivo:** permitir edição segura de lançamentos já criados, com trilho de auditoria e gestão de séries parceladas/recorrentes.

### N1 — Edição auditável de lançamentos
- **Estado:** **done** — tabela `financial_entry_edits` (RLS, índices), capability `financial.entries.edit`, endpoints de edição e histórico em `/finance/financial-entries/*`, registo de diffs por alteração.

### N2 — Edição inteligente de séries
- **Estado:** **done** — deteção pai/filho, preview de impacto, aplicação em lote da série (atualizar/criar/excluir), bloqueios para parcelas quitadas e auditoria individual (`edited`/`deleted`).

---

## Progresso vs PRD (síntese)

Para uma visão **por área funcional** (implementado / parcial / pendente) alinhada ao texto do PRD, usar **`bee-autoprofit-prd.md` §17 (v1.4+)**. Este ficheiro de épicos mantém o **débito técnico e de produto** ao nível de histórias; o PRD §17 evita duplicar tabelas longas aqui.

**Destaques (2026-04-21):** épicos **E3** e **E4** fecham o núcleo de **caixa do dia** descrito no PRD §7.5.

**Destaques (2026-04-22):** **L1** e **L2** fecham o **épico L** (shell + PWA) — documentado no PRD v1.2 / §17. **G1** e **G2** com fluxo de **rateio** na `FinancePage` e PRD v1.3 / §17.

**Destaques (2026-04-22+):** **K1** — tabela de **rentabilidade por venda** no dashboard (API + UI) alinhada ao PRD §11; rankings por ordenação.

**Foco corrente típico:** **Épico B** fechado no código (B1–B3, com reset por Resend + SMTP fallback); evolução FIPE (histórico, alertas) e melhorias administrativas conforme prioridade.

---

**Fim do documento de épicos e histórias**
