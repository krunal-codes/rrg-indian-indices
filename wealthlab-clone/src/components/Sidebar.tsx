import { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  LayoutGrid,
  FlaskConical,
  Calendar,
  Building2,
  TrendingUp,
  Eye,
  BookOpen,
  FileText,
  GraduationCap,
  Menu,
  Pin,
  ChevronRight,
} from 'lucide-react';

interface SidebarProps {
  collapsed: boolean;
  keepOpen: boolean;
  onToggleCollapse: () => void;
  onToggleKeepOpen: () => void;
}

export function Sidebar({
  collapsed,
  keepOpen,
  onToggleCollapse,
  onToggleKeepOpen,
}: SidebarProps) {
  const location = useLocation();
  const [openMenus, setOpenMenus] = useState<Record<string, boolean>>({});

  const toggleMenu = (key: string) => {
    setOpenMenus((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `group flex items-center gap-3 rounded-lg px-2.5 py-2 text-[13px] font-medium transition-colors ${
      isActive
        ? 'bg-[#2a3346] text-white'
        : 'text-slate-300 hover:bg-white/5 hover:text-white'
    }`;

  return (
    <aside
      className={`flex h-screen shrink-0 flex-col border-r border-white/10 bg-[#1e2432] text-slate-200 transition-all duration-200 ${
        collapsed ? 'w-[64px]' : 'w-[216px]'
      }`}
    >
      {/* Top controls */}
      <div className="flex h-14 items-center justify-between border-b border-white/10 px-3">
        <button
          type="button"
          onClick={onToggleCollapse}
          aria-label="Close navigation"
          className="flex h-8 w-8 items-center justify-center rounded-lg border border-white/15 bg-white/5 text-slate-300 hover:bg-white/10 hover:text-white"
        >
          <Menu className="h-4 w-4" />
        </button>

        {!collapsed && (
          <button
            type="button"
            onClick={onToggleKeepOpen}
            className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
              keepOpen
                ? 'border-sky-500/40 bg-sky-500/15 text-sky-300'
                : 'border-white/15 bg-white/5 text-slate-300 hover:text-white'
            }`}
          >
            <Pin className="h-3 w-3" />
            <span>Keep open</span>
          </button>
        )}
      </div>

      {/* Navigation */}
      <nav className="wl-scroll flex-1 overflow-y-auto px-2.5 py-3 space-y-4">
        {/* Primary */}
        <div className="space-y-0.5">
          <NavLink to="/dashboard" className={navLinkClass}>
            <LayoutGrid className="h-4 w-4 shrink-0 text-sky-400" />
            {!collapsed && <span>Dashboard</span>}
          </NavLink>
          <NavLink to="/analytics" className={navLinkClass}>
            <FlaskConical className="h-4 w-4 shrink-0 text-sky-400" />
            {!collapsed && <span>Analytics</span>}
          </NavLink>
        </div>

        {/* MARKET HEALTH */}
        <div>
          {!collapsed && (
            <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-slate-400">
              MARKET HEALTH
            </div>
          )}
          <div className="space-y-0.5">
            <NavLink to="/breadth" className={navLinkClass}>
              <span className="flex h-5 w-5 shrink-0 items-center justify-center text-[11px] font-bold text-amber-400">
                MB
              </span>
              {!collapsed && <span>Market Breadth</span>}
            </NavLink>
            <NavLink to="/weekly-recap" className={navLinkClass}>
              <Calendar className="h-4 w-4 shrink-0 text-violet-400" />
              {!collapsed && <span>Market Recap</span>}
            </NavLink>
            <NavLink to="/india-hf-macros" className={navLinkClass}>
              <span className="flex h-5 w-5 shrink-0 items-center justify-center text-[11px] font-bold text-teal-400">
                IE
              </span>
              {!collapsed && <span>Indian Economy</span>}
            </NavLink>
          </div>
        </div>

        {/* DEEP DIVE */}
        <div>
          {!collapsed && (
            <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-slate-400">
              DEEP DIVE
            </div>
          )}
          <div className="space-y-0.5">
            <div>
              <button
                type="button"
                onClick={() => toggleMenu('industry')}
                className="flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-[13px] font-medium text-slate-300 hover:bg-white/5 hover:text-white"
              >
                <span className="flex items-center gap-3">
                  <Building2 className="h-4 w-4 shrink-0 text-cyan-400" />
                  {!collapsed && <span>Industry</span>}
                </span>
                {!collapsed && (
                  <ChevronRight
                    className={`h-3.5 w-3.5 text-slate-400 transition-transform ${
                      openMenus.industry ? 'rotate-90' : ''
                    }`}
                  />
                )}
              </button>
              {!collapsed && openMenus.industry && (
                <div className="ml-7 mt-0.5 space-y-0.5 border-l border-white/10 pl-2.5">
                  <NavLink to="/industries" className={navLinkClass}>
                    Industries
                  </NavLink>
                  <NavLink to="/niftyindices" className={navLinkClass}>
                    Nifty Indices
                  </NavLink>
                </div>
              )}
            </div>

            <div>
              <button
                type="button"
                onClick={() => toggleMenu('stage2')}
                className={`flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-[13px] font-medium hover:bg-white/5 hover:text-white ${
                  location.pathname.startsWith('/stage2')
                    ? 'bg-[#2a3346] text-white'
                    : 'text-slate-300'
                }`}
              >
                <span className="flex items-center gap-3">
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center text-[11px] font-bold text-emerald-400">
                    S2
                  </span>
                  {!collapsed && <span>Stage 2</span>}
                </span>
                {!collapsed && (
                  <ChevronRight
                    className={`h-3.5 w-3.5 text-slate-400 transition-transform ${
                      openMenus.stage2 ? 'rotate-90' : ''
                    }`}
                  />
                )}
              </button>
              {!collapsed && openMenus.stage2 && (
                <div className="ml-7 mt-0.5 space-y-0.5 border-l border-white/10 pl-2.5">
                  <NavLink to="/stage2-stocks" className={navLinkClass}>
                    Stage 2 Stocks
                  </NavLink>
                  <NavLink to="/stage2-history" className={navLinkClass}>
                    Stage 2 History
                  </NavLink>
                </div>
              )}
            </div>

            <NavLink to="/rs-screen" className={navLinkClass}>
              <span className="flex h-5 w-5 shrink-0 items-center justify-center text-[11px] font-bold text-purple-400">
                RS
              </span>
              {!collapsed && <span>RS Analysis</span>}
            </NavLink>

            <div>
              <button
                type="button"
                onClick={() => toggleMenu('equity')}
                className="flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-[13px] font-medium text-slate-300 hover:bg-white/5 hover:text-white"
              >
                <span className="flex items-center gap-3">
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center text-[11px] font-bold text-amber-400">
                    EA
                  </span>
                  {!collapsed && <span>Equity Analysis</span>}
                </span>
                {!collapsed && (
                  <ChevronRight
                    className={`h-3.5 w-3.5 text-slate-400 transition-transform ${
                      openMenus.equity ? 'rotate-90' : ''
                    }`}
                  />
                )}
              </button>
              {!collapsed && openMenus.equity && (
                <div className="ml-7 mt-0.5 space-y-0.5 border-l border-white/10 pl-2.5">
                  <NavLink to="/equity-screen" className={navLinkClass}>
                    Equity Screen
                  </NavLink>
                  <NavLink to="/announcements" className={navLinkClass}>
                    Company Updates
                  </NavLink>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* TECHNICALS */}
        <div>
          {!collapsed && (
            <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-slate-400">
              TECHNICALS
            </div>
          )}
          <div className="space-y-0.5">
            <NavLink to="/setups" className={navLinkClass}>
              <span className="flex h-5 w-5 shrink-0 items-center justify-center text-[11px] font-bold text-rose-400">
                CS
              </span>
              {!collapsed && <span>Chart Setups</span>}
            </NavLink>
            <NavLink to="/wealthlab-multi-stage-indicator" className={navLinkClass}>
              <TrendingUp className="h-4 w-4 shrink-0 text-slate-300" />
              {!collapsed && <span>Multi-Stage Indicator</span>}
            </NavLink>
          </div>
        </div>

        {/* TRACKING */}
        <div>
          {!collapsed && (
            <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-slate-400">
              TRACKING
            </div>
          )}
          <div className="space-y-0.5">
            <NavLink to="/tracking" className={navLinkClass}>
              <Eye className="h-4 w-4 shrink-0 text-blue-400" />
              {!collapsed && <span>Tracking</span>}
            </NavLink>
            <NavLink to="/journal" className={navLinkClass}>
              <BookOpen className="h-4 w-4 shrink-0 text-emerald-400" />
              {!collapsed && <span>Journal</span>}
            </NavLink>
          </div>
        </div>

        {/* RESOURCES */}
        <div className="border-t border-white/10 pt-3 space-y-0.5">
          <a
            href="https://wealthlab.substack.com"
            target="_blank"
            rel="noreferrer"
            className="group flex items-center gap-3 rounded-lg px-2.5 py-2 text-[13px] font-medium text-slate-300 hover:bg-white/5 hover:text-white"
          >
            <FileText className="h-4 w-4 shrink-0 text-slate-400" />
            {!collapsed && <span>Articles &amp; Insights</span>}
          </a>
          <NavLink to="/courses" className={navLinkClass}>
            <GraduationCap className="h-4 w-4 shrink-0 text-rose-400" />
            {!collapsed && <span>Courses</span>}
          </NavLink>
        </div>
      </nav>
    </aside>
  );
}
