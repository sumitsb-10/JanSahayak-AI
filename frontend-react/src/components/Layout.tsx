import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  UserCheck,
  Search,
  CheckCircle2,
  FileSearch,
  ClipboardCheck,
  BookOpen,
  FolderKanban,
  Menu,
  X,
  Compass,
  ShieldCheck,
} from 'lucide-react';
import { apiClient } from '../api/client';
import type { HealthResponse } from '../types/api';
import { cn } from './ui';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/profile', label: 'Citizen Profile', icon: UserCheck },
  { to: '/schemes', label: 'Scheme Discovery', icon: Search },
  { to: '/results', label: 'Eligibility Results', icon: CheckCircle2 },
  { to: '/evidence', label: 'Evidence Explorer', icon: FileSearch },
  { to: '/documents', label: 'Document Readiness', icon: ClipboardCheck },
  { to: '/guide', label: 'Application Guide', icon: BookOpen },
  { to: '/cases', label: 'My Cases', icon: FolderKanban },
];

export function Layout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    let mounted = true;
    apiClient
      .getHealth()
      .then((data) => {
        if (mounted) {
          setHealth(data);
          setHealthError(false);
        }
      })
      .catch(() => {
        if (mounted) setHealthError(true);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const SidebarContent = () => (
    <div className="flex h-full flex-col justify-between">
      <div>
        <NavLink
          to="/"
          className="flex items-center gap-3 border-b border-slate-200 px-5 py-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0d9488]"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#0f2744] text-white">
            <Compass className="h-5 w-5 text-[#2dd4bf]" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-[#0f2744]">
              JanSahayak AI
            </div>
            <div className="text-[11px] font-medium text-slate-500">
              Benefits Intelligence
            </div>
          </div>
        </NavLink>

        <nav className="space-y-1 px-3 py-4" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0d9488]',
                    isActive
                      ? 'bg-[#0f2744] text-white'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-[#0f2744]'
                  )
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="border-t border-slate-200 p-4">
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
          <div className="flex items-center justify-between font-medium text-slate-700">
            <span>API Status</span>
            <span
              className={cn(
                'inline-flex items-center gap-1.5',
                healthError ? 'text-rose-600' : health ? 'text-emerald-700' : 'text-slate-500'
              )}
            >
              <span
                className={cn(
                  'h-2 w-2 rounded-full',
                  healthError ? 'bg-rose-500' : health ? 'bg-emerald-500' : 'bg-slate-400'
                )}
              />
              {healthError ? 'Offline' : health ? 'Online' : 'Checking...'}
            </span>
          </div>
          {health && (
            <p className="mt-1 text-[11px] text-slate-500">
              {health.indexed_schemes ?? 0} indexed scheme chunks · v{health.version}
            </p>
          )}
        </div>

        <div className="mt-3 flex items-start gap-2 text-[11px] text-slate-500">
          <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#0d9488]" />
          <span>Independent civic-tech guidance. Not affiliated with any government agency.</span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white lg:block">
        <div className="sticky top-0 h-screen overflow-y-auto">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile Header + Drawer */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 lg:hidden">
          <NavLink to="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0f2744] text-white">
              <Compass className="h-4 w-4 text-[#2dd4bf]" />
            </div>
            <span className="text-sm font-bold text-[#0f2744]">JanSahayak AI</span>
          </NavLink>
          <button
            type="button"
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
            className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0d9488]"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </header>

        {mobileOpen && (
          <div className="fixed inset-0 z-40 flex lg:hidden">
            <div
              className="fixed inset-0 bg-slate-900/40"
              onClick={() => setMobileOpen(false)}
            />
            <div className="relative z-50 w-72 bg-white shadow-xl">
              <SidebarContent />
            </div>
          </div>
        )}

        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <div className="mx-auto max-w-6xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
