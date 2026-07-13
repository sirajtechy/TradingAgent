import { Route, Routes, Navigate } from "react-router-dom";
import AppShell from "./layout/AppShell";
import TodayPage from "./pages/TodayPage";
import UniversePage from "./pages/UniversePage";
import BacktestLabPage from "./pages/BacktestLabPage";
import ResearchPage from "./pages/ResearchPage";
import DeskPage from "./pages/DeskPage";
import OpsPage from "./pages/OpsPage";

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<BacktestLabPage />} />
        <Route path="/today" element={<TodayPage />} />
        <Route path="/backtest" element={<Navigate to="/" replace />} />
        <Route path="/universe" element={<UniversePage />} />
        <Route path="/research" element={<ResearchPage />} />
        <Route path="/desk" element={<DeskPage />} />
        <Route path="/ops" element={<OpsPage />} />
      </Route>
    </Routes>
  );
}
