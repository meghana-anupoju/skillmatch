import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";

const TABS = [
  { to: "/", label: "Home", icon: "🏠", end: true },
  { to: "/skills", label: "Skills", icon: "🧩" },
  { to: "/match", label: "Match", icon: "🎯" },
  { to: "/verify", label: "Verify", icon: "✅" },
  { to: "/settings", label: "Me", icon: "👤" },
];

export function Layout() {
  const [online, setOnline] = useState(typeof navigator === "undefined" ? true : navigator.onLine);
  useEffect(() => {
    const on = () => setOnline(true), off = () => setOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => { window.removeEventListener("online", on); window.removeEventListener("offline", off); };
  }, []);
  return (
    <div className="shell">
      <header className="topbar"><strong>SkillMatch</strong>{!online && <span className="pill warn">Offline</span>}</header>
      <main className="content"><Outlet /></main>
      <nav className="tabbar" aria-label="Main">
        {TABS.map((t) => (
          <NavLink key={t.to} to={t.to} end={t.end} className={({ isActive }) => (isActive ? "tab active" : "tab")}>
            <span aria-hidden="true">{t.icon}</span><span>{t.label}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
