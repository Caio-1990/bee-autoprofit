import type { NavigateFunction } from "react-router-dom";

const SETUP_2FA = "/account/seguranca/setup-obrigatorio";

export function navigateAfterAuth(
  navigate: NavigateFunction,
  opts: { force2faSetup?: boolean; replace?: boolean },
): void {
  const replace = opts.replace ?? true;
  if (opts.force2faSetup === true) {
    navigate(SETUP_2FA, { replace });
    return;
  }
  navigate("/", { replace });
}
