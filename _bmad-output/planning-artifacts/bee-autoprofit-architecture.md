---
title: Arquitetura — Bee AutoProfit
version: 1.1
date: 2026-05-04
prd_ref: ./bee-autoprofit-prd.md
stepsCompleted: [synthetic-01]
status: draft
---

# Arquitetura de solução — Bee AutoProfit

Documento de decisões técnicas derivado do PRD (`planning-artifacts/bee-autoprofit-prd.md`), para alinhar implementação (backend FastAPI, PostgreSQL, frontend React).

---

## 1. Visão contextual

| Papel | Tecnologia |
|-------|------------|
| Cliente | SPA React (web responsiva, PWA opcional) |
| API | FastAPI (Python), JWT Bearer |
| Dados | PostgreSQL (multi-tenant, RLS) |
| Referência mercado | API pública (ex. BrasilAPI / FIPE), cache + fallback manual |
| Infra | VPS, segredos em variáveis de ambiente |

**Princípio:** regra de negócio e invariantes no **backend** e **domínio**; PostgreSQL sem lógica crítica em triggers/procedures; RLS como **última linha de defesa** alinhada ao `tenant_id`.

---

## 2. Contextos delimitados (DDD leve)

| Contexto | Responsabilidade |
|----------|------------------|
| **Identity & Access** | Utilizadores, convites (equipa e **registo de loja**), JWT, refresh (se adotado), reset de senha, perfis e permissões (capabilities), âmbito de dados por utilizador, **superadmin de plataforma** (`is_superadmin` → `superadmin.manage`) para emitir convites de novo tenant |
| **Tenancy** | Organização (loja), configurações da loja, isolamento por `tenant_id` |
| **Veículos & Ciclo de vida** | Veículo, estados, transições validadas, histórico append-only, `stock_start`, KPIs temporais derivados do histórico |
| **Financeiro** | Lançamentos (competência + caixa), vínculos a veículo/venda/custo loja, estornos referenciados, agregados para relatório |
| **Custos da loja & Rateio** | Lançamentos de custos fixos/variáveis, períodos mensais, reprocessamento quando há retroativos |
| **Comissão & Metas** | Regras configuráveis, cálculo sobre vendas/lucro |
| **Referência FIPE** | Cliente HTTP, cache, DTO estável; sem acoplar domínio financeiro à API externa |
| **Relatórios & Dashboard** | Queries de leitura, modo caixa vs competência, agregações por veículo e loja |
| **Integrações (futuro)** | Ports/adapters vazios ou stubs (CRM, WhatsApp) |

**Dependências principais:** Veículos → Financeiro (compra/venda); Financeiro → Rateio (dias em estoque); Identity → todos os contextos (tenant + permissões).

---

## 3. Arquitetura em camadas (backend)

```
app/
  api/                 # Routers FastAPI, dependências de auth, schemas Pydantic
  application/         # Casos de uso / orquestração, transações
  domain/              # Entidades, invariantes, máquina de estados, serviços de domínio
  infrastructure/      # SQLAlchemy repos, e-mail, HTTP FIPE, settings
```

- **API:** validação de entrada/saída, sem regra de negócio complexa.
- **Application:** um serviço por fluxo (ex. `TransitionVehicle`, `RegisterPosting`, `RunMonthlyAllocation`).
- **Domain:** `Vehicle`, `VehicleStateTransition`, `FinancialPosting`, políticas de transição e cálculo de KPIs.
- **Infrastructure:** persistência, migrações, clientes externos.

Testes: unitários no domínio; integração com BD (containers ou CI) para RLS e migrações.

---

## 4. Modelo de multi-tenant e segurança

### 4.1 Dados

- Todas as tabelas de negócio incluem `tenant_id` (UUID).
- JWT inclui `sub` (user id), `tenant_id` (ou lista se multi-loja no futuro — MVP: um tenant ativo por sessão) e claims mínimos para RBAC.

### 4.2 RLS (PostgreSQL)

- `SET app.current_tenant_id = '<uuid>'` por request (via pool ou middleware que executa `SET LOCAL` na transação).
- Políticas: `USING (tenant_id = current_setting('app.current_tenant_id')::uuid)` em tabelas tenant-scoped.
- Testes automatizados que provam que **não** há leakage entre tenants.

### 4.3 Autorização em duas camadas

1. **Aplicação:** verificar capabilities (ex. `vehicle.transition`, `finance.posting.write`) e âmbito (todos os veículos vs atribuídos).
2. **RLS:** garantia mesmo com bug em query ad-hoc.

### 4.4 Onboarding de tenant e superadmin

- **Tenant** inclui **CNPJ** normalizado (14 dígitos), único na tabela `tenants`.
- **Convite de registo** (`registration_invites`): `tenant_name`, `tenant_cnpj`, `email`, `token_hash`, `expires_at`, `used_at`, `note`; o token em claro só existe no momento da emissão.
- **Rotas:** `POST /api/v1/superadmin/registration-invites` (JWT + `superadmin.manage`; header opcional `X-Bee-Superadmin-Secret` se `SUPERADMIN_SECRET` configurado); `POST /api/v1/auth/register` consome o convite quando `REGISTRATION_REQUIRES_INVITE=true`, alinhando nome da loja, CNPJ e e-mail ao convite e marcando `used_at`.
- **Domínio:** validação de CNPJ em `domain/cnpj.py` (reutilizada na emissão e no registo).
- **Primeiro admin da loja:** role admin no novo `tenant_id`; `force_2fa_setup` na primeira sessão; **não** é `is_superadmin` salvo configuração manual posterior.

---

## 5. Máquina de estados (domínio)

- Estados e transições conforme PRD; validação centralizada num serviço `VehicleLifecycleService`.
- Persistência de cada transição na tabela `vehicle_state_transitions` (ou equivalente) com `from`, `to`, `at`, `reason` quando obrigatório.
- `stock_start` definido na primeira transição `rascunho → em_preparacao | disponivel`.
- **Invariantes:** venda só de `disponivel`; `vendido` e `cancelado` terminais conforme PRD; estornos só via lançamentos.

---

## 6. Modelo financeiro

### 6.1 Lançamentos

- Campos mínimos: `data_competencia`, `data_pagamento` (nullable), `valor`, `tipo` (receita/despesa), `status`, categorização, `vehicle_id` opcional, referência a **venda** (ex. `sale_id` ou grupo) para estornos.
- **Sem** flag `is_estornado`; indicadores derivados por somatório e vínculos.

### 6.2 Vendas

- Entidade `Sale` (ou conjunto de lançamentos com id de correlação) ligada a `vehicle_id`, data de competência da venda, valor; receitas parceladas como múltiplos lançamentos ou parcelas conforme modelagem escolhida na implementação.

### 6.3 Caixa vs competência

- Relatórios filtram por `data_competencia` ou `data_pagamento` conforme modo; UI deixa o modo explícito.

---

## 7. Rateio mensal

- **Input:** custos da loja no período; veículos elegíveis (não vendidos, `stock_start` definido).
- **Base:** dias no mês em estoque (regra PRD); recalcular quando há alteração retroativa de custos ou datas.
- Implementação: job idempotente por `(tenant_id, year, month)` ou reprocessamento sob demanda; persistir `allocation_lines` para auditoria.

---

## 8. Serviço FIPE

- Interface `FipeProvider` + implementação `BrasilApiFipeProvider`.
- Cache: tabela ou Redis (decisão na implementação); TTL configurável.
- Falha: degradar para entrada manual; logs estruturados.

---

## 9. API HTTP

- REST JSON, prefixo `/api/v1`.
- OpenAPI gerado pelo FastAPI.
- Erros: formato consistente (`code`, `message`, `details`).

Recursos exemplificativos (não exaustivo): `tenants`, `users`, `superadmin/registration-invites`, `auth/register`, `vehicles`, `vehicles/{id}/transitions`, `postings`, `store-costs`, `allocations`, `sales`, `simulations`, `fipe/lookup`, `dashboard`, `reports`.

---

## 10. Frontend

- React + Tailwind; roteamento; cliente HTTP com interceptors JWT.
- Estado servidor (TanStack Query ou equivalente) para listagens e caches.
- Tema claro/escuro (CSS variables ou Tailwind dark).
- Formulários alinhados aos contratos OpenAPI (geração opcional de tipos).

---

## 11. Integrações futuras

- Pacote `integrations/` com interfaces `CrmPort`, `WhatsAppPort`; implementações no-op até haver credenciais.

### 11.1 RevendaMais: notificações em tempo real

A importação XML RevendaMais usa processamento assíncrono com ARQ e entrega de status por WebSocket, eliminando o polling HTTP periódico que consultava `GET /integrations/import-logs/{id}/status`.

Fluxo implementado:

1. O frontend inicia a importação em `POST /api/v1/integrations/revendamais/import` e abre `wss://<host>/ws/import-status?token=JWT`.
2. A API FastAPI autentica o JWT no handshake WebSocket e registra a conexão em `ConnectionManager` por `tenant_id`.
3. O worker ARQ executa `crm_import_service.schedule_import_and_run_in_background()` e publica eventos no Redis Pub/Sub, canal `import_events`, usando a conexão Redis nativa do ARQ (`ctx["redis"]`).
4. O `WebSocketManager` escuta `import_events`, valida `tenant_id` do payload e faz broadcast apenas para conexões daquele tenant.
5. O frontend desempacota `payload.data`, filtra por `data.importLogId`, atualiza a UI, encerra loading em `completed`/`failed` e recarrega os dados relevantes.

Payload canônico de evento:

```json
{
  "type": "import_status_update",
  "tenant_id": "uuid",
  "data": {
    "importLogId": "uuid",
    "log_id": "uuid",
    "import_log_id": "uuid",
    "status": "completed",
    "vehicles_created": 37,
    "vehicles_updated": 0,
    "vehicles_skipped": 0,
    "error_message": null
  }
}
```

Estados publicados: `running` durante progresso (a cada 25 veículos), `completed` após commit da transação da importação e `failed` em exceções. O worker mantém logs explícitos antes/depois do `redis.publish` para diagnóstico operacional.

---

## 12. Observabilidade e operações

- Logs JSON: `request_id`, `tenant_id`, `user_id`, rota, latência.
- Healthcheck `/health` e readiness com verificação de BD.
- Migrações: Alembic; política de backup da VPS documentada para o operador. **Head actual (onboarding loja / CNPJ):** revisão `20260504_0018`.

---

## 13. Riscos técnicos e mitigação

| Risco | Mitigação |
|-------|-----------|
| RLS mal configurado | Testes de integração multi-tenant; revisão de checklist |
| Rateio retroativo complexo | Versões de snapshot mensal ou job de replay documentado |
| FIPE instável | Cache + manual obrigatório no PRD |

---

## 14. Próximo passo no método BMAD

Implementar histórias por prioridade (ver `bee-autoprofit-epics-and-stories.md`), começando por **fundação (tenant + auth + RLS)** e **veículos + histórico de estado**.

---

**Fim do documento de arquitetura**
