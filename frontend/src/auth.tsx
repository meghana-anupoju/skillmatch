import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { createApi, type Api } from "./api";
import { env } from "./env";
import { store, TOKEN_KEY } from "./storage";
import type { TokenResponse, User } from "./types";

interface AuthState {
  user: User | null;
  loading: boolean;
  signIn: (t: TokenResponse) => void;
  refreshUser: () => Promise<void>;
  signOut: () => void;
}
const AuthContext = createContext<AuthState | null>(null);
const ApiContext = createContext<Api | null>(null);

export function useAuth(): AuthState {
  const v = useContext(AuthContext);
  if (!v) throw new Error("useAuth must be used inside AuthProvider");
  return v;
}
export function useApi(): Api {
  const v = useContext(ApiContext);
  if (!v) throw new Error("useApi must be used inside ApiProvider");
  return v;
}

/** Lets tests (and the app) supply their own API object. */
export function ApiProvider({ api, children }: { api: Api; children: ReactNode }) {
  return <ApiContext.Provider value={api}>{children}</ApiContext.Provider>;
}

export function AuthProvider({ children, api: injected }: { children: ReactNode; api?: Api }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(() => !!store.get(TOKEN_KEY));

  const signOut = useCallback(() => {
    store.clearAll();
    setUser(null);
  }, []);

  const api = useMemo(
    () => injected ?? createApi({ baseUrl: env.apiUrl, getToken: () => store.get(TOKEN_KEY), onUnauthorized: signOut }),
    [injected, signOut],
  );

  useEffect(() => {
    if (!store.get(TOKEN_KEY)) return;
    let cancelled = false;
    api.me()
      .then((u) => { if (!cancelled) setUser(u); })
      .catch((e) => { if (!cancelled && e?.status !== 0) store.clearAll(); })   // keep the token if only offline
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [api]);

  const value: AuthState = {
    user, loading,
    signIn: (t) => { store.set(TOKEN_KEY, t.access_token); setUser(t.user); setLoading(false); },
    refreshUser: async () => setUser(await api.me()),
    signOut,
  };
  return (
    <ApiContext.Provider value={api}>
      <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
    </ApiContext.Provider>
  );
}
