// Checks the built app (dist/) has what an installable, offline-capable PWA needs. Run after `vite build`.
import { existsSync, readFileSync } from "node:fs";

const problems = [];
const need = (cond, msg) => { if (!cond) problems.push(msg); };
const read = (f) => (existsSync(`dist/${f}`) ? readFileSync(`dist/${f}`, "utf8") : "");

for (const f of ["index.html", "sw.js", "manifest.webmanifest", "icon.svg", "icon-192.png", "icon-512.png", "icon-maskable-512.png"]) {
  need(existsSync(`dist/${f}`), `missing dist/${f}`);
}
let m = {};
try { m = JSON.parse(read("manifest.webmanifest")); } catch { problems.push("manifest is not valid JSON"); }
need(m.name === "SkillMatch" && m.short_name, "manifest needs name and short_name");
need(m.display === "standalone", "manifest display must be standalone");
need(m.start_url === "/" && m.scope === "/", "manifest start_url and scope must be /");
need(/^#[0-9a-f]{6}$/i.test(m.theme_color ?? "") && /^#[0-9a-f]{6}$/i.test(m.background_color ?? ""), "manifest colours missing");
const icons = m.icons ?? [];
need(icons.some((i) => i.sizes === "192x192"), "manifest needs a 192x192 icon");
need(icons.some((i) => i.sizes === "512x512" && !i.purpose), "manifest needs a 512x512 icon");
need(icons.some((i) => i.purpose === "maskable"), "manifest needs a maskable icon");
for (const i of icons) need(existsSync(`dist/${i.src}`), `icon file ${i.src} is missing`);

const html = read("index.html");
need(/name="viewport"[^>]*viewport-fit=cover/.test(html), "index.html needs the viewport meta tag with viewport-fit=cover");
need(/rel="manifest"/.test(html), "index.html must link the manifest");

const sw = read("sw.js");
need(sw.includes("precacheAndRoute"), "service worker does not precache the app files");
need(!/registerRoute\([^)]*(api|auth|localhost)/i.test(sw), "service worker must never cache API calls (they carry the login token)");
need(!sw.includes("localhost:8000"), "service worker mentions the API address");

if (problems.length) { console.error("BUILD CHECK FAILED:\n- " + problems.join("\n- ")); process.exit(1); }
console.log("build check passed: manifest, icons, viewport and offline file are in place; API calls are not cached");
