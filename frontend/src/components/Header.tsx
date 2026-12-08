import React, { useState } from 'react';
import { Check, Compass, KeyRound, Menu, Moon, Share2, ShieldCheck, Sun } from 'lucide-react';
import type { HealthResponse } from '../types/api';

export interface HeaderProps {
  title: string;
  subtitle: string;
  darkMode: boolean;
  onToggleTheme: () => void;
  onOpenMobileMenu: () => void;
  guidedDemoOpen: boolean;
  onToggleGuidedDemo: () => void;
  operatorUnlocked: boolean;
  onOpenOperatorAuth: () => void;
  health?: HealthResponse;
  healthLoading?: boolean;
  healthError?: boolean;
}

const Header: React.FC<HeaderProps> = ({
  title,
  subtitle,
  darkMode,
  onToggleTheme,
  onOpenMobileMenu,
  guidedDemoOpen,
  onToggleGuidedDemo,
  operatorUnlocked,
  onOpenOperatorAuth,
  health,
  healthLoading,
  healthError,
}) => {
  const [copied, setCopied] = useState(false);

  const handleShare = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const modelEntries = health?.components ? Object.entries(health.components) : [];

  return (
    <header className="sticky top-0 z-20 bg-[var(--bg-sidebar)]/85 backdrop-blur-md border-b border-[var(--border-color)] transition-colors duration-300">
      <div className="min-h-[72px] lg:h-[83px] px-4 lg:px-8 py-2.5 lg:py-0 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0 flex-1">
          <button
            type="button"
            onClick={onOpenMobileMenu}
            className="lg:hidden p-2 rounded-xl bg-white/5 border border-[var(--border-color)] text-[var(--text-primary)] shrink-0"
            aria-label="Open navigation menu"
          >
            <Menu className="w-5 h-5" />
          </button>

          <div className="min-w-0">
            <h2 className="text-base lg:text-xl font-bold text-[var(--text-primary)] tracking-tight truncate">
              {title}
            </h2>
            {subtitle && <p className="text-xs text-[var(--text-secondary)] mt-0.5 truncate">{subtitle}</p>}
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0 ml-auto">
          <div
            className="hidden 2xl:flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] text-[11px]"
            aria-label="Model availability"
          >
            {healthLoading ? (
              <span className="text-sky-400 font-medium animate-pulse">Waking API…</span>
            ) : healthError ? (
              <span className="text-amber-400 font-medium">API health unavailable</span>
            ) : modelEntries.length > 0 ? (
              modelEntries.map(([name, ready]) => (
                <span
                  key={name}
                  className={`px-1.5 py-0.5 rounded font-mono whitespace-nowrap ${
                    ready
                      ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                      : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                  }`}
                  title={`${name}: ${ready ? 'ready' : 'unavailable (503)'}`}
                >
                  {name.replace(/_/g, ' ')}: {ready ? 'ready' : 'off'}
                </span>
              ))
            ) : (
              <span className="text-[var(--text-secondary)]">Models: unknown</span>
            )}
          </div>

          <button
            type="button"
            onClick={onOpenOperatorAuth}
            className={`px-3 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap transition ${
              operatorUnlocked
                ? 'prism-active text-[var(--text-primary)]'
                : 'bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-[var(--text-primary)]'
            }`}
            title="Authenticate with X-API-Key (sessionStorage only)"
          >
            {operatorUnlocked ? (
              <>
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                <span className="hidden sm:inline">Operator Active</span>
              </>
            ) : (
              <>
                <KeyRound className="w-3.5 h-3.5 text-sky-400 shrink-0" />
                <span className="hidden sm:inline">Operator Sign-In</span>
              </>
            )}
          </button>

          <button
            type="button"
            onClick={onToggleGuidedDemo}
            className={`px-3 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap transition ${
              guidedDemoOpen
                ? 'prism-active text-[var(--text-primary)]'
                : 'bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-[var(--text-primary)]'
            }`}
          >
            <Compass className="w-3.5 h-3.5 shrink-0" />
            <span className="hidden sm:inline">Guided Demo</span>
          </button>

          <button
            type="button"
            onClick={handleShare}
            className="p-2.5 rounded-xl bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-[var(--text-primary)] transition shrink-0"
            aria-label={copied ? 'Link copied' : 'Share URL'}
            title={copied ? 'Link copied!' : 'Copy shareable URL for current tab and filters'}
          >
            {copied ? <Check className="w-4 h-4 text-emerald-400" /> : <Share2 className="w-4 h-4" />}
          </button>

          <button
            type="button"
            onClick={onToggleTheme}
            className="p-2.5 rounded-xl bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-[var(--text-primary)] transition shrink-0"
            aria-label={darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            title={darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
          >
            {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-sky-400" />}
          </button>
        </div>
      </div>
    </header>
  );
};

export default Header;
