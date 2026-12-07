import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  FileText,
  MessageSquare,
  GitCompareArrows,
  Compass,
  Settings,
  LogOut,
  Menu,
  X,
  CarFront,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/documents', label: 'Brochures & Docs', icon: FileText },
  { to: '/chat', label: 'AI Consultant Chat', icon: MessageSquare },
  { to: '/compare', label: 'Vehicle Comparison', icon: GitCompareArrows },
  { to: '/recommend', label: 'Recommendation Engine', icon: Compass },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function Layout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, signOut } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await signOut();
    navigate('/login');
  };

  const displayName =
    user?.user_metadata?.full_name || user?.email?.split('@')[0] || 'Consultant';

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-navy-900 border-r border-navy-700/70">
      {/* Brand Header */}
      <div className="px-5 py-5 border-b border-navy-700/70 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-hyundai-red to-rose-700 flex items-center justify-center shadow-lg shadow-hyundai-red/20">
            <CarFront className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-base font-bold text-white tracking-tight leading-tight">
              SmartDrive <span className="text-hyundai-red">AI</span>
            </h1>
            <p className="text-[11px] text-slate-400 font-medium tracking-wide uppercase">
              Hyundai Consultant
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800"
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-hyundai-red/15 text-white border border-hyundai-red/40 shadow-sm'
                    : 'text-slate-300 hover:text-white hover:bg-navy-800/80 border border-transparent'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0 text-hyundai-red" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      {/* User Footer */}
      <div className="p-4 border-t border-navy-700/70 bg-navy-950/40">
        <div className="flex items-center gap-3 mb-3">
          <div className="w-9 h-9 rounded-full bg-navy-700 border border-navy-600 flex items-center justify-center text-sm font-bold text-white uppercase">
            {displayName.slice(0, 2)}
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-sm font-semibold text-white truncate">{displayName}</p>
            <p className="text-xs text-slate-400 truncate">{user?.email}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-slate-300 bg-navy-800 hover:bg-hyundai-red hover:text-white border border-navy-700 transition-colors"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-navy-950 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative w-72 max-w-[85vw] h-full z-10">
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Mobile Bar */}
        <header className="lg:hidden sticky top-0 z-30 bg-navy-900/95 backdrop-blur border-b border-navy-700/70 px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-hyundai-red flex items-center justify-center">
              <CarFront className="w-4 h-4 text-white" />
            </div>
            <span className="font-bold text-white text-sm">
              SmartDrive <span className="text-hyundai-red">AI</span>
            </span>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="p-2 rounded-lg text-slate-300 hover:bg-navy-800"
            aria-label="Open navigation"
          >
            <Menu className="w-5 h-5" />
          </button>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
