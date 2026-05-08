# Bee AutoProfit — API (FastAPI)

Backend do SaaS de rentabilidade por veículo. Estrutura em camadas: `api` → `application` → `domain` → `infrastructure`.

## Requisitos

- Python 3.11+
- PostgreSQL 15+ (recomendado; necessário para `gen_random_uuid()` nas migrações, se usado no futuro)

## Configuração

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -e ".[dev]"
```

Copie `.env.example` para `.env` e defina `DATABASE_URL` (ou `DB_*`). Em **Windows**, use **`127.0.0.1`** em vez de `localhost` se o login à BD der **timeout** (asyncpg pode tentar IPv6 `::1` primeiro).

```
DATABASE_URL=postgresql+asyncpg://usuario:senha@127.0.0.1:5432/bee_autoprofit
```

Se ainda falhar com SSL local: `DATABASE_SSL_DISABLE=true` no `.env`. Reinicie o uvicorn após alterar a URL.

### `FATAL: sorry, too many clients already`

O Postgres atingiu o limite de ligações (`max_connections`). Cada processo da API mantém até **`DATABASE_POOL_SIZE` + `DATABASE_MAX_OVERFLOW`** ligações (por defeito 3+5). Some: vários terminais com `uvicorn --reload`, DBeaver/pgAdmin, outras apps — tudo consome slots.

1. Feche clientes SQL que não precise (ou desligue ligações idle).
2. Deixe **só um** `uvicorn` a apontar para essa BD.
3. No `.env`, baixe o pool, por exemplo: `DATABASE_POOL_SIZE=2`, `DATABASE_MAX_OVERFLOW=2`, e reinicie o uvicorn.
4. Na VPS, se tiver acesso de superuser: `SHOW max_connections;` e `SELECT count(*) FROM pg_stat_activity;` — avalie subir `max_connections` ou usar PgBouncer no futuro.

Para **Alembic** (migrações síncronas), a mesma URL é convertida automaticamente para `postgresql+psycopg://` em `alembic/env.py`.

## Migrações

```bash
set DATABASE_URL=postgresql+psycopg://usuario:senha@localhost:5432/bee_autoprofit
alembic upgrade head
```

(Em Linux/macOS use `export`.)

## Executar a API

```bash
uvicorn bee_autoprofit.main:app --reload --app-dir src
```

- Saúde: `GET http://127.0.0.1:8000/api/v1/health`
- Readiness (PostgreSQL): `GET http://127.0.0.1:8000/api/v1/ready`
- OpenAPI: `http://127.0.0.1:8000/docs`

## Autenticação (Épico B)

Defina no `.env` pelo menos **`JWT_SECRET_KEY`** (valor longo e aleatório em produção).

| Método | Rota |
|--------|------|
| Registo (loja + admin) | `POST /api/v1/auth/register` — corpo: `tenant_name`, `email`, `password` |
| Login | `POST /api/v1/auth/login` — `email`, `password` → `access_token` (Bearer) |
| Perfil | `GET /api/v1/auth/me` — cabeçalho `Authorization: Bearer <token>` |
| Esqueci a senha | `POST /api/v1/auth/forgot-password` — `email` (tenta **Resend** e, em fallback, **SMTP**; sem ambos, o link aparece nos logs da API) |
| Redefinir senha | `POST /api/v1/auth/reset-password` — `token`, `new_password` |

### Recuperação de senha (Resend + SMTP fallback)

1. Defina **`PUBLIC_APP_URL`** com a URL exacta do SPA (ex.: `https://app.sualoja.pt`). O link no e-mail aponta para `{PUBLIC_APP_URL}/redefinir-senha?token=…`.
2. Crie uma API key em [Resend](https://resend.com) e defina **`RESEND_API_KEY`** no `.env`.
3. Defina **`MAIL_FROM`** com um endereço do domínio que verificou no Resend (em testes pode usar `onboarding@resend.dev` só com o remetente por defeito da API).
4. (Opcional) Configure fallback SMTP no `.env`: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` e `MAIL_FROM`.
5. Reinicie o `uvicorn` e teste `POST /api/v1/auth/forgot-password` com um e-mail de utilizador existente.

A tabela `users` não usa RLS (o login precisa localizar por e-mail sem contexto de tenant); o isolamento por `tenant_id` aplica-se nas restantes entidades.

## RBAC e âmbito (Épico C)

- **Capacidades** por perfil em `domain/capabilities.py` (`Capability.*`), com **`permission_overrides`** em JSON por utilizador (checklist: `true` adiciona, `false` remove em relação ao perfil).
- **`vehicle_scope`:** `all` (toda a loja) ou `assigned` (só veículos atribuídos — uso pleno no Épico D).

| Método | Rota | Permissão |
|--------|------|-----------|
| Listar utilizadores | `GET /api/v1/users` | `users.read` |
| Criar utilizador | `POST /api/v1/users` | `users.manage` |
| Atualizar (perfil, âmbito, overrides, ativo) | `PATCH /api/v1/users/{user_id}` | `users.manage` |

Apenas **admin** pode criar/editar utilizadores com perfil **admin**.

Migração: `alembic upgrade head` (revisão `20250420_0003`).

## Multi-tenant e RLS

Tabelas de negócio com `tenant_id` devem ter políticas RLS alinhadas a `set_config('app.current_tenant_id', ...)`. A tabela `tenant_scoped_rows` é um exemplo (substituir por entidades reais nas próximas histórias).

## SPA React (Épico L) e CORS

O repositório inclui `frontend/` (Vite). Em desenvolvimento o Vite faz proxy de `/api` para esta API; em produção ou pedidos diretos do browser, defina **`CORS_ORIGINS`** no `.env` (lista separada por vírgulas, ex.: `https://app.exemplo.com`).

## Importação Revendamais em background (ARQ + Redis + WebSocket)

A rota `POST /api/v1/integrations/revendamais/import` enfileira o processamento no **Redis** via **ARQ**; o worker executa `asyncpg`/SQLAlchemy no mesmo código que `crm_import_service.schedule_import_and_run_in_background`.

1. Suba um Redis acessível e defina **`REDIS_HOST`**, **`REDIS_PORT`** (e opcionalmente **`REDIS_DB`**) no `.env` (ver `.env.example`).
2. Arranque a API (`uvicorn`); no arranque é criado um pool Redis (se falhar, a importação manual responde **503** até o Redis estar disponível) e o `WebSocketManager` passa a escutar o canal Pub/Sub `import_events`.
3. Noutro terminal, a partir de `backend/`:

   ```bash
   arq bee_autoprofit.worker.WorkerSettings
   ```

   (Use o mesmo `PYTHONPATH`/`pip install -e .` que a API; em Docker veja `docker-compose.yml` na raiz do repositório.)

4. O frontend abre `wss://<host>/ws/import-status?token=JWT` e recebe eventos em tempo real; não há polling periódico de status durante a importação.

O agendador diário (APScheduler) continua a correr **no processo da API**; só a importação manual passou a depender do worker ARQ.

### Eventos de importação em tempo real

O worker publica eventos no Redis Pub/Sub usando a conexão nativa do ARQ (`ctx["redis"]`):

- Canal: `import_events`.
- Eventos: `running` durante progresso (a cada 25 veículos), `completed` após commit final da importação e `failed` em caso de erro.
- Logs esperados: mensagens explícitas antes e depois do `redis.publish`, incluindo payload, `tenant_id`, `log_id`, `status` e quantidade de subscribers retornada pelo Redis.

Payload enviado ao WebSocket:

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

O `ConnectionManager` roteia a mensagem apenas para conexões WebSocket do mesmo `tenant_id`. O frontend filtra pelo `data.importLogId` da importação iniciada.

### Roteamento em produção

O proxy reverso precisa encaminhar tanto `/api` quanto `/ws` para o serviço FastAPI. No Traefik, a regra de produção deve consolidar os dois prefixos no mesmo router para evitar conflito entre HTTP e WebSocket:

```yaml
traefik.enable: "true"
traefik.docker.lbswarm: "true"
traefik.http.routers.bee-api.entrypoints: websecure
traefik.http.routers.bee-api.tls.certresolver: letsencryptresolver
traefik.http.routers.bee-api.rule: Host(`beeautoprofit.flowbee.com.br`) && (PathPrefix(`/api`) || PathPrefix(`/ws`))
traefik.http.services.bee-api.loadbalancer.server.port: "8000"
```

## Testes

```bash
pytest
```
