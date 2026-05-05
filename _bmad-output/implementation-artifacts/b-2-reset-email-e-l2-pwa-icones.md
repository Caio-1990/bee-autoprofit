# Story B2 + L2: Reset por e-mail e instalação PWA (ícones)

Status: done

**Chave:** `b-2-reset-email-e-l2-pwa-icones`  
**Épicos:** B — Identidade, JWT e recuperação de senha; L — Frontend shell e UX  
**Fonte:** [bee-autoprofit-epics-and-stories.md](../planning-artifacts/bee-autoprofit-epics-and-stories.md) (B2, L2)  
**Data do documento:** 2026-04-28

---

## Objetivo

Consolidar dois ajustes de produção:

1. recuperação de senha com envio real por e-mail (Resend + fallback SMTP);
2. instalação PWA com ícone final do app (incluindo assets maskable) e branding Bee AutoProfit.

## Entregas realizadas

- **Reset de senha**
  - fluxo `POST /auth/forgot-password` e `POST /auth/reset-password` mantido;
  - envio principal por Resend (`RESEND_API_KEY`);
  - fallback por SMTP quando Resend não envia;
  - documentação de env atualizada (`README` e `.env.example`).

- **PWA / instalação**
  - manifesto com ícones `any` e `maskable`;
  - geração de PNGs via script (`npm run generate-icons`);
  - ajustes de cache-busting do manifesto/ícones para refletir atualização no install;
  - nome do app preservado como **Bee AutoProfit**.

## Dev Notes

### Configuração mínima recomendada

- Definir `PUBLIC_APP_URL` corretamente no backend.
- Para envio de e-mail, usar:
  - Resend: `RESEND_API_KEY` + `MAIL_FROM`, ou
  - SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`.

### Observação operacional

Após trocar ícone/nome de PWA, alguns browsers mantêm cache do app instalado. Em caso de artefato antigo, desinstalar e instalar novamente.

---

## Dev Agent Record

### Completion Notes

- Fix aplicado e validado em build frontend.
- README frontend atualizado para espelhar o estado real do PWA.

### File List

- `backend/src/bee_autoprofit/application/auth_service.py`
- `backend/src/bee_autoprofit/infrastructure/smtp_mail.py`
- `backend/src/bee_autoprofit/infrastructure/resend_mail.py`
- `backend/.env.example`
- `backend/README.md`
- `frontend/public/manifest.webmanifest`
- `frontend/index.html`
- `frontend/scripts/generate-pwa-icons.mjs`
- `frontend/public/pwa-180.png`
- `frontend/public/pwa-192.png`
- `frontend/public/pwa-512.png`
- `frontend/public/pwa-192-maskable.png`
- `frontend/public/pwa-512-maskable.png`
- `frontend/README.md`
