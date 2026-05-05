import { useCallback, useEffect, useState } from "react";
import { apiJson, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { AuthMe } from "../types/authMe";

export type UseAuthMeResult = {
  me: AuthMe | null | undefined;
  refetch: () => void;
};

export function useAuthMe(): UseAuthMeResult {
  const { token, setToken } = useAuth();
  const [me, setMe] = useState<AuthMe | null | undefined>(undefined);
  const [reloadKey, setReloadKey] = useState(0);
  const refetch = useCallback(() => setReloadKey((k) => k + 1), []);

  useEffect(() => {
    if (!token) {
      setMe(null);
      return;
    }
    let active = true;
    setMe(undefined);
    apiJson<AuthMe>("/auth/me", { token })
      .then((r) => {
        if (active) {
          setMe(r);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          // Evita loop de navegação quando há token expirado/inválido salvo.
          if (err instanceof ApiError && err.status === 401) {
            setToken(null);
          }
          setMe(null);
        }
      });
    return () => {
      active = false;
    };
  }, [token, reloadKey, setToken]);

  return { me, refetch };
}
