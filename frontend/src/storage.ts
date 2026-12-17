/** localStorage that never throws (it can be blocked or full). */
export const store = {
  get(key: string): string | null {
    try { return localStorage.getItem(key); } catch { return null; }
  },
  set(key: string, value: string) {
    try { localStorage.setItem(key, value); } catch { /* ignore */ }
  },
  remove(key: string) {
    try { localStorage.removeItem(key); } catch { /* ignore */ }
  },
  /** Remove every saved item that belongs to the app (used on logout so a shared phone keeps nothing). */
  clearAll() {
    try {
      Object.keys(localStorage).filter((k) => k.startsWith("sm:")).forEach((k) => localStorage.removeItem(k));
    } catch { /* ignore */ }
  },
};
export const TOKEN_KEY = "sm:token";

export function saveCache(userId: number, key: string, data: unknown) {
  store.set(`sm:cache:${userId}:${key}`, JSON.stringify({ at: Date.now(), data }));
}
export function readCache<T>(userId: number, key: string): { at: number; data: T } | null {
  const raw = store.get(`sm:cache:${userId}:${key}`);
  if (!raw) return null;
  try { return JSON.parse(raw) as { at: number; data: T }; } catch { return null; }
}
