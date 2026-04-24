/** Heurística para telemóvel/tablet (user agent + Client Hints quando existir). */

export function isLikelyMobileAuthenticatorDevice(): boolean {
  if (typeof navigator === "undefined") {
    return false;
  }
  const nav = navigator as Navigator & {
    userAgentData?: { mobile?: boolean; platform?: string };
  };
  if (nav.userAgentData?.mobile === true) {
    return true;
  }
  const ua = navigator.userAgent || "";
  return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(ua);
}
