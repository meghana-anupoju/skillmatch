import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { registerSW } from "virtual:pwa-register";
import App from "./App";
import { AuthProvider } from "./auth";
import "./styles.css";

// Remember the browser's "install this app" offer so Settings can show a button for it.
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  (window as unknown as { __installPrompt: Event }).__installPrompt = e;
  window.dispatchEvent(new Event("sm-install-ready"));
});
registerSW({ immediate: true });

createRoot(document.getElementById("root")!).render(
  <StrictMode><AuthProvider><App /></AuthProvider></StrictMode>,
);
