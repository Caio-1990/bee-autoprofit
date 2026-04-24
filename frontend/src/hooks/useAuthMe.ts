import { useCallback, useEffect, useState } from "react";
import { apiJson } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { AuthMe } from "../types/authMe";

export type UseAuthMeResult = {
  me: AuthMe | null | undefined;
  refetch: () => void;
};

export function useAuthMe(): UseAuthMeResult {
  const { token } = useAuth();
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
      .catch(() => {
        if (active) {
          setMe(null);
        }
      });
    return () => {
      active = false;
    };
  }, [token, reloadKey]);

  return { me, refetch };
}
