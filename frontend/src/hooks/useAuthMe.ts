import { useCallback, useEffect, useState } from "react";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { AuthMe } from "../types/authMe";

export type UseAuthMeResult = {
  me: AuthMe | null | undefined;
  isLoading: boolean;
  refetch: () => void;
};

type AuthMeState = {
  token: string | null;
  me: AuthMe | null | undefined;
  isLoading: boolean;
};

const subscribers = new Set<() => void>();
let state: AuthMeState = { token: null, me: undefined, isLoading: false };
let inFlight: Promise<void> | null = null;
let inFlightToken: string | null = null;
let redirectingToLogin = false;

function publish(next: Partial<AuthMeState>) {
  state = { ...state, ...next };
  subscribers.forEach((subscriber) => subscriber());
}

function shouldResetSession(err: unknown): boolean {
  return err instanceof ApiError && (err.status === 401 || err.status === 429);
}

function redirectToLoginOnce() {
  if (redirectingToLogin || window.location.pathname === "/login") {
    return;
  }
  redirectingToLogin = true;
  window.location.href = "/login";
}

function resetSession(setToken: (token: string | null) => void) {
  inFlight = null;
  inFlightToken = null;
  setToken(null);
  publish({ token: null, me: null, isLoading: false });
  redirectToLoginOnce();
}

function ensureAuthMe(
  token: string | null,
  setToken: (token: string | null) => void,
  opts: { force?: boolean } = {},
) {
  if (!token) {
    inFlight = null;
    inFlightToken = null;
    publish({ token: null, me: null, isLoading: false });
    return;
  }

  if (!opts.force && state.token === token && state.me !== undefined) {
    return;
  }

  if (inFlight && inFlightToken === token) {
    return;
  }

  inFlightToken = token;
  publish({ token, me: opts.force ? state.me : undefined, isLoading: true });

  inFlight = apiJson<AuthMe>("/auth/me", { token })
    .then((r) => {
      if (inFlightToken === token) {
        publish({ token, me: r, isLoading: false });
      }
    })
    .catch((err: unknown) => {
      if (inFlightToken !== token) {
        return;
      }
      if (shouldResetSession(err)) {
        resetSession(setToken);
        return;
      }
      publish({ token, me: null, isLoading: false });
    })
    .finally(() => {
      if (inFlightToken === token) {
        inFlight = null;
        inFlightToken = null;
      }
    });
}

export function useAuthMe(): UseAuthMeResult {
  const { token, setToken } = useAuth();
  const [localState, setLocalState] = useState<Omit<AuthMeState, "token">>(() =>
    !token
      ? { me: null, isLoading: false }
      : state.token === token
        ? { me: state.me, isLoading: state.isLoading }
        : { me: undefined, isLoading: true },
  );
  const refetch = useCallback(() => {
    ensureAuthMe(token, setToken, { force: true });
  }, [token, setToken]);

  useEffect(() => {
    const syncLocalState = () => {
      if (!token || state.token === token || state.token === null) {
        setLocalState({ me: state.me, isLoading: state.isLoading });
      }
    };

    subscribers.add(syncLocalState);
    ensureAuthMe(token, setToken);
    syncLocalState();

    return () => {
      subscribers.delete(syncLocalState);
    };
  }, [token, setToken]);

  return { me: localState.me, isLoading: localState.isLoading, refetch };
}
