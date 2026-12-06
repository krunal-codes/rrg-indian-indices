import { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { DashboardPage } from './pages/DashboardPage';
import { Stage2StocksPage } from './pages/Stage2StocksPage';
import { SetupsPage as SetupsViewPage } from './pages/SetupsPage';
import { IndiaMacrosPage } from './pages/IndiaMacrosPage';
import { WeeklyRecapPage } from './pages/WeeklyRecapPage';
import { IndustriesPage } from './pages/IndustriesPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { BreadthPage } from './pages/BreadthPage';
import { NiftyIndicesPage } from './pages/NiftyIndicesPage';
import { RsScreenPage } from './pages/RsScreenPage';
import { EquityScreenPage } from './pages/EquityScreenPage';
import { TrackingPage } from './pages/TrackingPage';
import { JournalPage } from './pages/JournalPage';
import {
  AnalyticsBreadthPage,
  ScreenerPage,
  GroupListPage,
  SetupsPage,
  AnnouncementsPage,
  StockDetailPage,
  CoursesPage,
  AccountPlanPage,
  GenericInfoPage,
} from './pages/SubPages';

export function App() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [keepOpen, setKeepOpen] = useState(true);
  const [selectedSymbol, setSelectedSymbol] = useState('NSE:MAHABANK');
  const [addWidgetSignal, setAddWidgetSignal] = useState(0);

  return (
    <BrowserRouter>
      <div className="flex h-screen w-screen overflow-hidden bg-[#f3f5f9]">
        <Sidebar
          collapsed={sidebarCollapsed}
          keepOpen={keepOpen}
          onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
          onToggleKeepOpen={() => setKeepOpen((k) => !k)}
        />

        <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
          <TopBar
            onSelectSymbol={setSelectedSymbol}
            onAddWidgetClick={() => setAddWidgetSignal((n) => n + 1)}
          />

          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route
              path="/dashboard"
              element={
                <DashboardPage
                  selectedSymbol={selectedSymbol}
                  onSelectSymbol={setSelectedSymbol}
                  addWidgetSignal={addWidgetSignal}
                />
              }
            />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/breadth" element={<BreadthPage />} />
            <Route path="/weekly-recap" element={<WeeklyRecapPage />} />
            <Route path="/india-hf-macros" element={<IndiaMacrosPage />} />
            <Route path="/industries" element={<IndustriesPage />} />
            <Route path="/niftyindices" element={<NiftyIndicesPage />} />
            <Route path="/stage2-stocks" element={<Stage2StocksPage />} />
            <Route path="/stage2-history" element={<Stage2StocksPage />} />
            <Route path="/rs-screen" element={<RsScreenPage />} />
            <Route path="/equity-screen" element={<EquityScreenPage />} />
            <Route path="/announcements" element={<AnnouncementsPage />} />
            <Route path="/setups" element={<SetupsViewPage />} />
            <Route
              path="/wealthlab-multi-stage-indicator"
              element={<GenericInfoPage title="WealthLab Multi-Stage Indicator" subtitle="TradingView Pine Script & Stage 2 Indicator Access" />}
            />
            <Route path="/tracking" element={<TrackingPage />} />
            <Route path="/journal" element={<JournalPage />} />
            <Route path="/courses" element={<CoursesPage />} />
            <Route path="/notes" element={<GenericInfoPage title="My Notes" subtitle="Personal research notes & stock theses" />} />
            <Route path="/alerts" element={<AnnouncementsPage />} />
            <Route path="/profile" element={<AccountPlanPage title="Profile & Preferences" />} />
            <Route path="/plan" element={<AccountPlanPage title="Subscription & Plan" />} />
            <Route path="/stocks/:symbol" element={<StockDetailPage />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </div>

        {/* Floating Help / Assistant Avatar matching bottom-right */}
        <button
          type="button"
          aria-label="Help Center"
          className="fixed bottom-4 right-4 z-40 flex h-12 w-12 items-center justify-center rounded-full bg-white shadow-lg ring-1 ring-slate-200 hover:scale-105 transition-transform"
        >
          <img src="/icons/help-center-v10.png" alt="Help" className="h-10 w-10 rounded-full object-cover" />
        </button>
      </div>
    </BrowserRouter>
  );
}

export default App;
