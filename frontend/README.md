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

### Importação RevendaMais em tempo real

A tela de integrações não faz polling periódico para acompanhar a importação RevendaMais. Após `POST /api/v1/integrations/revendamais/import`, o hook `useImportWebSocket` abre `/ws/import-status?token=JWT` na mesma origem da API e escuta eventos enviados pelo backend.

Formato recebido pelo WebSocket:

```json
{
  "type": "import_status_update",
  "tenant_id": "uuid",
  "data": {
    "importLogId": "uuid",
    "status": "completed",
    "vehicles_created": 37,
    "vehicles_updated": 0,
    "error_message": null
  }
}
```

O frontend desempacota `payload.data`, filtra por `data.importLogId` e entrega o objeto ao `useRevendamaisImport`. Eventos `running` mantêm o loading ativo; `completed` desliga o loading, mostra a mensagem de sucesso e recarrega os dados da tela; `failed` desliga o loading e mostra erro.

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

- `public/manifest.webmanifest` define instalação em modo `standalone`, `scope` / `start_url` e o nome do app (**Bee AutoProfit**).
- `public/sw.js` é um service worker mínimo (network-only, sem cache offline de assets versionados).
- O registo do SW acontece apenas em produção (`import.meta.env.PROD`) por `src/registerServiceWorker.ts`; em `npm run dev` fica desligado.
- Ícones utilizados no install:
  - `pwa-180.png`, `pwa-192.png`, `pwa-512.png` (`purpose: any`)
  - `pwa-192-maskable.png`, `pwa-512-maskable.png` (`purpose: maskable`)
- Fonte dos ícones: `public/pwa-icon.svg`. Para regenerar PNGs:

```bash
npm run generate-icons
```

- Em casos de cache agressivo do browser/OS (nome ou ícone antigo), desinstale o PWA e instale novamente após novo build/deploy.
