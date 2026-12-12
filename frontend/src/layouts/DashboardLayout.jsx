import React, { useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  BrainCircuit,
  Compass,
  DollarSign,
  FileText,
  FolderKanban,
  LayoutDashboard,
  Lightbulb,
  Menu,
  Palette,
  Settings,
  Sparkles,
  X,
} from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'overview', label: 'Overview Dashboard', icon: LayoutDashboard },
  { id: 'campaigns', label: 'Campaign Management', icon: FolderKanban },
  { id: 'analytics', label: 'Campaign Analytics', icon: BarChart3 },
  { id: 'predictions', label: 'AI Predictions', icon: BrainCircuit },
  { id: 'anomalies', label: 'Anomaly Detection', icon: AlertTriangle },
  { id: 'budget', label: 'Budget Optimization', icon: DollarSign },
  { id: 'creatives', label: 'Creative Analysis', icon: Palette },
  { id: 'recommendations', label: 'AI Recommendations', icon: Lightbulb },
  { id: 'strategy', label: 'Campaign Strategy', icon: Compass },
  { id: 'reports', label: 'Reports', icon: FileText },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export default function DashboardLayout({
  activeTab,
  onSelectTab,
  backendHealthy,
  children,
}) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const activeItem = NAV_ITEMS.find((n) => n.id === activeTab) || NAV_ITEMS[0];

  const SidebarContent = () => (
    <div className="flex flex-col h-full navy-glass text-slate-100">
      <div className="px-5 py-5 border-b border-white/10 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-900/40">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-white">
              MarketMind AI
            </h1>
            <p className="text-[11px] text-indigo-200/80">
              Performance Intelligence
            </p>
          </div>
        </div>
        <button
          type="button"
          className="lg:hidden text-slate-300 hover:text-white"
          onClick={() => setMobileOpen(false)}
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                onSelectTab(item.id);
                setMobileOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                isActive
                  ? 'bg-gradient-to-r from-blue-600 to-purple-600 text-white shadow-md shadow-indigo-950/50'
                  : 'text-slate-300 hover:bg-white/10 hover:text-white'
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-white/10 text-xs">
        <div className="rounded-xl bg-white/5 border border-white/10 p-3 flex items-center justify-between">
          <span className="text-slate-300 flex items-center gap-2">
            <Activity className="w-4 h-4 text-indigo-400" />
            API Status
          </span>
          <span
            className={`inline-flex items-center gap-1.5 font-semibold ${
              backendHealthy ? 'text-emerald-400' : 'text-rose-400'
            }`}
          >
            <span
              className={`w-2 h-2 rounded-full ${
                backendHealthy ? 'bg-emerald-400' : 'bg-rose-400'
              }`}
            />
            {backendHealthy ? 'Online' : 'Offline'}
          </span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative w-64 max-w-[80vw] h-full z-10">
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-20 bg-white/90 backdrop-blur-md border-b border-slate-200 px-4 sm:px-6 py-3.5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div>
              <h2 className="text-lg font-bold text-slate-900">
                {activeItem.label}
              </h2>
              <p className="text-xs text-slate-500 hidden sm:block">
                AI-Driven Performance Marketing &amp; Campaign Optimization System
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="hidden md:inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-200">
              Google Ads &amp; Meta Ads Unified Intelligence
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto space-y-6">
          {children}
        </main>
      </div>
    </div>
  );
}
