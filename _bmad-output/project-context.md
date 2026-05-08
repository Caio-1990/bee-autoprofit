---
project_name: LojaParola
user_name: CAIO_
date: 2026-05-04
sections_completed:
  - technology_stack
  - language_rules
  - framework_rules
  - testing_rules
  - quality_rules
  - workflow_rules
  - anti_patterns
status: complete
optimized_for_llm: true
---

# Project Context for AI Agents

_Este ficheiro fixa regras e padrões críticos para implementação no repositório. Priorizar detalhes pouco óbvios que os LLMs costumam violar._

---

## Technology Stack & Versions

| Camada | Tecnologia / notas |
|--------|-------------------|
| Backend | Python **3.11+**, **FastAPI** (pyproject: `fastapi>=0.115`, `uvicorn[standard]>=0.32`), WebSocket para notificações em tempo real |
| ORM / DB | **SQLAlchemy 2** async (`asyncpg`), **Alembic** migrações; **PostgreSQL** 15+; **psycopg** para Alembic síncrono |
| Auth | JWT (**PyJWT**), passwords **argon2** (`passlib[argon2]`) |
| HTTP cliente / XML | **httpx** (FIPE / APIs externas), **defusedxml** para XML RevendaMais |
| Jobs / tempo real | **ARQ + Redis** para importação RevendaMais; Redis Pub/Sub canal `import_events` para broadcast WebSocket |
| Lint / testes backend | **Ruff** (`E`, `F`, `I`, `UP`), **pytest** + pytest-asyncio |
| Frontend | **React 19**, **React Router 7**, **Vite 8**, **TypeScript** ~6 strict (`verbatimModuleSyntax`, `strict`, `noUnusedLocals`) |

**Execução API:** `uvicorn bee_autoprofit.main:app --reload --app-dir src` a partir de `backend/`. Rotas sob prefixo documentado em OpenAPI (`/docs`).

---

## Critical Implementation Rules

### Language-Specific Rules

- **Python:** `target-version = py311` (Ruff). Imports ordenados (Ruff `I`). Alembic: ignores específicos em `per-file-ignores` — não remover sem rever migrações.
- **TypeScript:** `strict` obrigatório; respeitar `verbatimModuleSyntax` nos imports/exportações.
- **Async backend:** rotas e serviços async onde já é o padrão; não bloquear o event loop com I/O síncrono pesado.

### Framework-Specific Rules

- **FastAPI:** routers em `bee_autoprofit.api.routes`; dependências de auth/tenant nos endpoints sensíveis. Erros HTTP consistentes (ex.: JSON com detalhe).
- **React:** componentes funcionais; rotas protegidas conforme shell existente (`ProtectedRoute`, layout autenticado).
- **Domínio financeiro / veículos:** invariantes no **backend/domínio** — PRD exige histórico de estado, vendas só de `disponivel`, estorno **sem** mudar estado `vendido` nem usar flag booleana isolada como fonte de verdade para “estornado”.

### Testing Rules

- Backend: testes em `backend/tests`; `asyncio_mode = auto`. Preferir testes de integração para RLS/isolamento de tenant quando mexer em dados sensíveis.
- Ao adicionar regra de negócio crítica (transição de estado, rateio, estorno), incluir ou atualizar teste que falhe se a regra for violada.

### Code Quality & Style Rules

- **Ruff** linha 100 no backend; não desligar regras globalmente para “facilitar”.
- Frontend: TypeScript sem `any` solto; manter hierarquia de pastas em `frontend/src` alinhada ao que já existe.
- **Segredos:** apenas `.env` / variáveis de ambiente — nunca commitar credenciais; JWT e SMTP são sensíveis.

### Development Workflow Rules

- Backend: copiar `.env.example` → `.env`; documentação em `backend/README.md`.
- **Windows:** em falhas de ligação PostgreSQL, usar **`127.0.0.1`** em vez de `localhost`; se SSL local falhar, `DATABASE_SSL_DISABLE=true` conforme README.
- Migrações: comandos Alembic com URL compatível (`postgresql+psycopg` para tooling síncrono).

### Critical Don't-Miss Rules

- **Multi-tenant:** todas as operações de dados de negócio devem respeitar `tenant_id` e políticas RLS — leakage entre lojas é falha grave.
- **Onboarding de loja:** tenant tem **CNPJ** único (14 dígitos validados no domínio). Convites de registo são emitidos por utilizador com **`is_superadmin`** (capability `superadmin.manage`); token do convite só como hash na BD. Registo público pode exigir convite (`REGISTRATION_REQUIRES_INVITE`); alinhar PRD `_bmad-output/planning-artifacts/bee-autoprofit-prd.md` v1.9+ ao mudar este fluxo.
- **Modos financeiros:** UI de relatórios/dashboards deve manter **caixa vs competência** explícitos (PRD); não misturar modos sem indicação clara ao utilizador.
- **FIPE:** cache e fallback manual; nunca FIPE como única fonte de decisão crítica; override manual permitido.
- **RevendaMais tempo real:** importações manuais usam ARQ; o worker publica eventos `running/completed/failed` no Redis Pub/Sub (`import_events`) e a API repassa por WebSocket filtrando por `tenant_id`. Não reintroduzir polling HTTP de status no frontend.
- **RevendaMais XML:** parser deve permanecer em `defusedxml`, com limite de tamanho, limite de veículos por importação, validação de raiz e sanitização de campos. Não usar `xml.etree.ElementTree` direto para dados externos.
- **PWA:** service worker/registo apenas em produção se for o padrão já adoptado no projeto — não duplicar lógica inconsistente.

---

## Usage Guidelines

**Para agentes de IA**

- Ler este ficheiro antes de alterar código.
- Em caso de dúvida entre atalhos e PRD/arquitetura em `_bmad-output/planning-artifacts/`, prevalece o PRD e a arquitetura acordada.
- Actualizar este ficheiro quando a stack ou invariantes mudarem.

**Para humanos**

- Manter o documento enxuto; remover regras que se tornem óbvias com o tempo.
- Rever após mudanças major em dependências ou em RLS/RBAC.

Última actualização: 2026-05-04
