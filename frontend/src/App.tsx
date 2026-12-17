import { HashRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import { Layout } from "./components/Layout";
import { Loading } from "./components/ui";
import { Consent } from "./pages/Consent";
import { Home } from "./pages/Home";
import { Login } from "./pages/Login";
import { MatchPage } from "./pages/Match";
import { MatchResultPage } from "./pages/MatchResult";
import { QuizPage } from "./pages/Quiz";
import { ResumePage } from "./pages/Resume";
import { RoadmapPage } from "./pages/Roadmap";
import { SettingsPage } from "./pages/Settings";
import { SkillsPage } from "./pages/Skills";
import { VerifyPage } from "./pages/Verify";

function RequireUser() {
  const { user, loading } = useAuth();
  if (loading) return <Loading />;
  return user ? <Outlet /> : <Navigate to="/login" replace />;
}
function RequireConsent() {
  const { user } = useAuth();
  return user?.consent_at ? <Outlet /> : <Navigate to="/consent" replace />;
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<RequireUser />}>
        <Route path="/consent" element={<Consent />} />
        <Route element={<RequireConsent />}>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="resume" element={<ResumePage />} />
            <Route path="skills" element={<SkillsPage />} />
            <Route path="match" element={<MatchPage />} />
            <Route path="match/:id" element={<MatchResultPage />} />
            <Route path="roadmap/:id" element={<RoadmapPage />} />
            <Route path="verify" element={<VerifyPage />} />
            <Route path="verify/:skill" element={<QuizPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return <HashRouter><AppRoutes /></HashRouter>;
}
