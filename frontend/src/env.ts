/** Read on every use (not once at start-up) so tests and hosting can change them. */
export const env = {
  get apiUrl(): string { return (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000"; },
  get googleClientId(): string { return (import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined) ?? ""; },
  get devLogin(): boolean { return import.meta.env.VITE_ENABLE_DEV_LOGIN === "true"; },
};
