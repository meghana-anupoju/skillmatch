import { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "./auth";
import { ApiError } from "./api";
import { readCache, saveCache } from "./storage";

export interface Loaded<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
  /** Set (milliseconds) when the data on screen is a saved copy shown because the phone is offline. */
  staleSince: number | null;
  reload: () => void;
}

/** Loads data; remembers the last good copy per user so it can still be shown offline. */
export function useLoad<T>(cacheKey: string | null, loader: () => Promise<T>, deps: unknown[] = []): Loaded<T> {
  const { user } = useAuth();
  const [state, setState] = useState<{ data: T | null; error: string | null; loading: boolean; staleSince: number | null }>(
    { data: null, error: null, loading: true, staleSince: null });
  const [tick, setTick] = useState(0);
  const loaderRef = useRef(loader);
  loaderRef.current = loader;

  useEffect(() => {
    let cancelled = false;
    setState((s) => ({ ...s, loading: true, error: null }));
    loaderRef.current()
      .then((data) => {
        if (cancelled) return;
        if (user && cacheKey) saveCache(user.id, cacheKey, data);
        setState({ data, error: null, loading: false, staleSince: null });
      })
      .catch((e: unknown) => {
        if (cancelled) return;
        const offline = e instanceof ApiError && e.offline;
        const cached = offline && user && cacheKey ? readCache<T>(user.id, cacheKey) : null;
        if (cached) setState({ data: cached.data, error: null, loading: false, staleSince: cached.at });
        else setState({ data: null, error: e instanceof Error ? e.message : "Something went wrong.", loading: false, staleSince: null });
      });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cacheKey, user?.id, tick, ...deps]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { ...state, reload };
}
