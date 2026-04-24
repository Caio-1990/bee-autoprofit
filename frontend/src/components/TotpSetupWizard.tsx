import { useCallback, useEffect, useState, type FormEvent } from "react";
import QRCode from "qrcode";
import { apiJson, ApiError } from "../api/client";
import { isLikelyMobileAuthenticatorDevice } from "../lib/device";
import type { AuthMe } from "../types/authMe";

type TotpStart = { secret_base32: string; otpauth_uri: string };
type TotpConfirm = { backup_codes: string[] };

type TotpSetupWizardProps = {
  token: string;
  refetchMe: () => void;
  variant: "mandatory" | "settings";
  /** Após guardar códigos de recuperação (fluxo obrigatório). */
  onMandatoryFinished?: () => void;
};

export function TotpSetupWizard({
  token,
  refetchMe,
  variant,
  onMandatoryFinished,
}: TotpSetupWizardProps) {
  const isMobile = isLikelyMobileAuthenticatorDevice();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [setup, setSetup] = useState<TotpStart | null>(null);
  const [confirmCode, setConfirmCode] = useState("");
  const [backupCodes, setBackupCodes] = useState<string[] | null>(null);
  const [qrDataUrl, setQrDataUrl] = useState<string | null>(null);
  const [copyState, setCopyState] = useState<"idle" | "ok" | "err">("idle");
  const [copying, setCopying] = useState(false);
  const [openAuthTried, setOpenAuthTried] = useState(false);

  useEffect(() => {
    if (!setup?.otpauth_uri || isMobile) {
      setQrDataUrl(null);
      return;
    }
    let cancelled = false;
    QRCode.toDataURL(setup.otpauth_uri, { width: 280, margin: 2, errorCorrectionLevel: "M" })
      .then((url) => {
        if (!cancelled) {
          setQrDataUrl(url);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setQrDataUrl(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [setup?.otpauth_uri, isMobile]);

  const copySecret = useCallback(async () => {
    if (!setup?.secret_base32) return;
    setCopying(true);
    setCopyState("idle");
    try {
      await navigator.clipboard.writeText(setup.secret_base32);
      setCopyState("ok");
      window.setTimeout(() => setCopyState("idle"), 2500);
    } catch {
      setCopyState("err");
    } finally {
      setCopying(false);
    }
  }, [setup?.secret_base32]);

  async function onStartSetup(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    setBackupCodes(null);
    setQrDataUrl(null);
    try {
      const res = await apiJson<TotpStart>("/auth/me/totp/setup/start", {
        method: "POST",
        token,
      });
      setSetup(res);
      setConfirmCode("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Não foi possível iniciar o 2FA.");
    } finally {
      setBusy(false);
    }
  }

  async function onConfirmSetup(e: FormEvent) {
    e.preventDefault();
    if (!setup) return;
    setError(null);
    setBusy(true);
    try {
      const res = await apiJson<TotpConfirm>("/auth/me/totp/setup/confirm", {
        method: "POST",
        token,
        body: JSON.stringify({ code: confirmCode }),
      });
      setBackupCodes(res.backup_codes);
      setSetup(null);
      setConfirmCode("");
      refetchMe();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Código incorrecto.");
    } finally {
      setBusy(false);
    }
  }

  function tryOpenAuthenticator(uri: string) {
    setOpenAuthTried(true);
    try {
      window.location.assign(uri);
    } catch {
      /* ignorar */
    }
  }

  if (backupCodes) {
    return (
      <div className="form-stack totp-wizard">
        <p>
          <strong>Passo 3 — Guarde os códigos de recuperação</strong> num sítio seguro (cofre de palavras-passe ou
          impressão). Cada código só serve uma vez.
        </p>
        <ul className="totp-backup-list">
          {backupCodes.map((c) => (
            <li key={c}>{c}</li>
          ))}
        </ul>
        <button
          type="button"
          className="btn primary btn-pill"
          disabled={busy}
          onClick={() => {
            void (async () => {
              setBusy(true);
              try {
                await apiJson<AuthMe>("/auth/me", { token });
                refetchMe();
                setBackupCodes(null);
                if (variant === "mandatory" && onMandatoryFinished) {
                  onMandatoryFinished();
                }
              } finally {
                setBusy(false);
              }
            })();
          }}
        >
          Continuar
        </button>
      </div>
    );
  }

  if (!setup) {
    return (
      <div className="form-stack totp-wizard">
        <ol className="totp-steps muted">
          <li>Instale uma aplicação autenticadora (Google Authenticator, Authy ou Microsoft Authenticator).</li>
          <li>Carregue em «Preparar configuração» para gerar o segredo.</li>
          <li>No telemóvel: abra pela ligação ou copie o segredo manualmente.</li>
          <li>Introduza o código de 6 dígitos que a aplicação mostra para concluir.</li>
        </ol>
        <form onSubmit={onStartSetup}>
          <button type="submit" className="btn primary btn-pill" disabled={busy}>
            {busy ? "A preparar…" : "Preparar configuração"}
          </button>
        </form>
      </div>
    );
  }

  return (
    <form onSubmit={onConfirmSetup} className="form-stack totp-wizard">
      <p className="muted" style={{ marginTop: 0 }}>
        <strong>Passo 2 —</strong> Abra a aplicação autenticadora e adicione esta conta. Depois introduza o código de
        6 dígitos que aparece na aplicação (renova a cada ~30 segundos).
      </p>

      {!isMobile && qrDataUrl ? (
        <div className="totp-qr-wrap">
          <img src={qrDataUrl} alt="QR Code para configurar o 2FA na aplicação autenticadora" width={280} height={280} />
          <p className="muted" style={{ fontSize: "0.82rem", margin: "0.5rem 0 0" }}>
            Digitalize com a aplicação no telemóvel.
          </p>
        </div>
      ) : null}

      {!isMobile && !qrDataUrl && setup.otpauth_uri ? (
        <p className="muted">Não foi possível gerar o QR Code neste dispositivo. Use o segredo abaixo ou copie para uma aplicação no telemóvel.</p>
      ) : null}

      {isMobile ? (
        <div className="form-stack">
          <p className="muted" style={{ margin: 0 }}>
            No telemóvel não digitalize o ecrã: use o botão para abrir a aplicação ou copie o segredo manualmente.
          </p>
          <button
            type="button"
            className="btn primary btn-pill"
            disabled={busy}
            onClick={() => tryOpenAuthenticator(setup.otpauth_uri)}
          >
            Abrir no Google Authenticator / app
          </button>
          {openAuthTried ? (
            <p className="muted" style={{ fontSize: "0.85rem", margin: 0 }}>
              Se nada abrir, toque em «Copiar segredo», abra manualmente o Google Authenticator (ou Authy / Microsoft
              Authenticator) → «Entrada manual» e cole o segredo.
            </p>
          ) : null}
        </div>
      ) : null}

      <div>
        <p className="muted" style={{ marginBottom: "0.35rem", fontSize: "0.9rem" }}>
          Segredo (entrada manual)
        </p>
        <div className={`totp-secret-box${isMobile ? " totp-secret-box--mobile" : ""}`}>{setup.secret_base32}</div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginTop: "0.5rem" }}>
          <button
            type="button"
            className="btn secondary btn-pill"
            disabled={busy || copying}
            onClick={() => void copySecret()}
          >
            {copying ? "A copiar…" : "Copiar segredo"}
          </button>
          {copyState === "ok" ? (
            <span className="totp-copy-ok" aria-live="polite">
              Copiado para a área de transferência.
            </span>
          ) : null}
          {copyState === "err" ? (
            <span className="error" style={{ fontSize: "0.85rem" }}>
              Não foi possível copiar automaticamente — seleccione o texto acima.
            </span>
          ) : null}
        </div>
      </div>

      <label>
        Código de 6 dígitos da aplicação
        <input
          inputMode="numeric"
          pattern="[0-9]*"
          maxLength={8}
          value={confirmCode}
          onChange={(e) => setConfirmCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
          autoComplete="one-time-code"
          placeholder="000000"
          required
        />
      </label>
      <p className="muted" style={{ fontSize: "0.82rem", margin: 0 }}>
        Abra o Google Authenticator (ou Authy / Microsoft Authenticator) e introduza o código de 6 dígitos que está a
        ver na aplicação.
      </p>

      {error ? <p className="error">{error}</p> : null}

      <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
        <button type="submit" className="btn primary btn-pill" disabled={busy || confirmCode.length !== 6}>
          {busy ? "A confirmar…" : "Confirmar e activar"}
        </button>
        {variant === "settings" ? (
          <button
            type="button"
            className="btn secondary btn-pill"
            disabled={busy}
            onClick={() => {
              setSetup(null);
              setConfirmCode("");
              setError(null);
              setQrDataUrl(null);
              setOpenAuthTried(false);
            }}
          >
            Cancelar
          </button>
        ) : null}
      </div>
    </form>
  );
}
