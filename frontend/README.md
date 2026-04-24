# Bee AutoProfit — Web (Épico L1)

SPA React (Vite + TypeScript): login com JWT, rotas protegidas, tema claro/escuro persistido em `localStorage` (`bee-autoprofit-theme`), navegação mínima.

## Desenvolvimento

1. API FastAPI em `http://127.0.0.1:8000` (ver `backend/README.md`).
2. Nesta pasta:

```bash
npm install
npm run dev
```

O Vite faz **proxy** de `/api` para o backend, por isso o cliente usa URLs relativas `/api/v1/...` por defeito.

**`npm run preview` (porta 4173):** o proxy está também em `preview` no `vite.config`. O backend tem de estar acessível no destino do proxy (por omissão `http://127.0.0.1:8000`). Se a API correr noutra porta, crie `frontend/.env`:

```env
VITE_DEV_PROXY_TARGET=http://127.0.0.1:PORTA_DO_UVIcorn
```

### Consola: 503 em `/api/v1/...`

- **503** no pedido (ou mensagem de que não liga ao PostgreSQL): a API responde mas a base de dados não — confirme `DATABASE_URL` / `DB_*` no `backend/.env`, serviço Docker do Postgres, ou túnel SSH. Diagnóstico: `GET http://127.0.0.1:8000/api/v1/ready` (ou a mesma origem que o proxy).
- Se o **uvicorn** não estiver na mesma máquina/porta que o proxy, o proxy devolve erro; ajuste `VITE_DEV_PROXY_TARGET` ou suba a API em `:8000`.

### Consola: 404 em `.../allocations/...`

- Quando ainda **não existe** rateio para aquele mês, a API passa a devolver **200** com `null` (não 404), para evitar barulho na consola. Se ainda vir 404, faça `npm run build` de novo e use o `preview` actualizado.

## Produção / outro host da API

Defina `VITE_API_BASE_URL` (sem barra final), por exemplo:

```bash
set VITE_API_BASE_URL=https://api.exemplo.com
npm run build
```

Ajuste também `CORS_ORIGINS` no backend para o domínio do frontend.

## PWA (Épico L2, mínimo)

- `public/manifest.webmanifest` — nome, `standalone`, ícones (SVG), `scope` / `start_url`.
- `public/sw.js` — service worker mínimo (todos os pedidos vão à rede; sem cache offline de assets com hash).
- Em **`npm run build`** / preview em HTTPS (ou localhost), o browser pode oferecer **“Instalar app”**; o registo do SW só corre em **produção** (`import.meta.env.PROD`), não em `npm run dev`.
- Para ícones **PNG 192/512** (melhor cartão de instalação em alguns Android), podes acrescentar ficheiros em `public/` e referenciá-los no manifest.
