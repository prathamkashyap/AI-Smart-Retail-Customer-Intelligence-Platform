import React from 'react';
import {
  BarChart3,
  BotMessageSquare,
  ChevronLeft,
  ChevronRight,
  LayoutDashboard,
  LineChart,
  MessageSquareHeart,
  PackageSearch,
  Sparkles,
  UserCheck,
  X,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import type { TabId } from '../types/api';

interface MenuItem {
  id: TabId;
  label: string;
  icon: LucideIcon;
}

const MENU_ITEMS: MenuItem[] = [
  { id: 'dashboard', label: 'Overview', icon: LayoutDashboard },
  { id: 'retail', label: 'Retail Intelligence', icon: LineChart },
  { id: 'face', label: 'Customer Intelligence', icon: UserCheck },
  { id: 'product', label: 'Product Classifier', icon: PackageSearch },
  { id: 'sentiment', label: 'Sentiment Analysis', icon: MessageSquareHeart },
  { id: 'chatbot', label: 'FAQ Chatbot', icon: BotMessageSquare },
  { id: 'stats', label: 'Analytics & Logs', icon: BarChart3 },
];

export interface SidebarProps {
  activeTab: TabId;
  onSelectTab: (tab: TabId) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onSelectTab,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}) => {
  const handlePick = (id: TabId) => {
    onSelectTab(id);
    onCloseMobile();
  };

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-30 lg:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      <aside
        aria-label="Primary navigation"
        className={`${
          collapsed ? 'lg:w-20' : 'lg:w-64'
        } w-64 bg-[var(--bg-sidebar)] border-r border-[var(--border-color)] flex flex-col justify-between h-screen fixed lg:sticky top-0 left-0 z-40 transition-all duration-300 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div>
          <div className="p-5 border-b border-[var(--border-color)] flex items-center justify-between gap-2">
            <div className="flex items-center gap-3 min-w-0">
              <div className="p-2.5 bg-gradient-to-tr from-indigo-600 to-violet-500 rounded-xl shadow-lg shadow-indigo-500/30 shrink-0">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              {!collapsed && (
                <div className="min-w-0">
                  <h1 className="font-bold text-lg text-[var(--text-primary)] tracking-tight leading-none truncate">
                    SmartRetail
                  </h1>
                  <span className="text-xs text-indigo-400 font-medium">AI Intelligence v2.0</span>
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={onToggleCollapse}
              className="hidden lg:inline-flex p-1.5 rounded-lg bg-slate-500/10 hover:bg-slate-500/20 border border-[var(--border-color)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition"
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
            </button>

            <button
              type="button"
              onClick={onCloseMobile}
              className="lg:hidden p-1.5 rounded-lg bg-slate-500/10 text-[var(--text-secondary)]"
              aria-label="Close navigation menu"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <nav className="p-3 space-y-1.5">
            {MENU_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handlePick(item.id)}
                  title={collapsed ? item.label : undefined}
                  aria-label={item.label}
                  aria-current={isActive ? 'page' : undefined}
                  className={`w-full flex items-center ${
                    collapsed ? 'justify-center px-2' : 'gap-3 px-4'
                  } py-3 rounded-xl font-medium text-sm transition-all duration-200 ${
                    isActive
                      ? 'bg-gradient-to-r from-indigo-600 to-indigo-700 text-white shadow-lg shadow-indigo-600/30 font-semibold'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-slate-500/10'
                  }`}
                >
                  <Icon className={`w-5 h-5 shrink-0 ${isActive ? 'text-white' : 'text-[var(--text-secondary)]'}`} />
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </button>
              );
            })}
          </nav>
        </div>

        {!collapsed && (
          <div className="p-4 m-3 rounded-xl bg-[var(--bg-primary)] border border-[var(--border-color)] text-xs text-[var(--text-secondary)]">
            <p className="font-semibold text-[var(--text-primary)]">FastAPI + ONNX + NLP</p>
            <p className="mt-1">Public demos + operator analytics</p>
          </div>
        )}
      </aside>
    </>
  );
};

export default Sidebar;
