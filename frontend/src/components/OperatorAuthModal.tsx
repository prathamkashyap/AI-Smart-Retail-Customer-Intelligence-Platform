import React, { useState } from 'react';
import { Eye, EyeOff, KeyRound, ShieldCheck, Trash2, X } from 'lucide-react';
import { clearOperatorKey, getOperatorKey, setOperatorKey } from '../services/api';

interface OperatorAuthModalProps {
  open: boolean;
  onClose: () => void;
  onAuthChange: (unlocked: boolean) => void;
}

const OperatorAuthModal: React.FC<OperatorAuthModalProps> = ({ open, onClose, onAuthChange }) => {
  const existing = getOperatorKey();
  const [keyInput, setKeyInput] = useState(existing);
  const [showKey, setShowKey] = useState(false);

  if (!open) return null;

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = keyInput.trim();
    if (!trimmed) return;
    setOperatorKey(trimmed);
    onAuthChange(true);
    onClose();
  };

  const handleClear = () => {
    clearOperatorKey();
    setKeyInput('');
    onAuthChange(false);
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label="Operator API Key Sign-In"
    >
      <div className="w-full max-w-md p-6 rounded-2xl glass-panel relative overflow-hidden space-y-5">
        <div className="prism-hairline absolute top-0 left-0 right-0" />

        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl prism-active">
              {existing ? <ShieldCheck className="w-4 h-4 text-emerald-400" /> : <KeyRound className="w-4 h-4 text-sky-400" />}
            </div>
            <div>
              <h3 className="text-base font-bold text-[var(--text-primary)]">Operator Access</h3>
              <p className="text-xs text-[var(--text-secondary)]">
                Unlock live Postgres analytics, Retail Intelligence, and Logs.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-white/10 text-[var(--text-secondary)]"
            aria-label="Close operator sign-in"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="operator-api-key" className="text-xs font-semibold text-[var(--text-secondary)] block">
              X-API-Key
            </label>
            <div className="relative">
              <input
                id="operator-api-key"
                type={showKey ? 'text' : 'password'}
                value={keyInput}
                onChange={(e) => setKeyInput(e.target.value)}
                placeholder="Paste operator API key..."
                autoComplete="off"
                className="w-full pl-3.5 pr-10 py-2.5 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] text-sm font-mono text-[var(--text-primary)] placeholder-[var(--text-secondary)] focus:outline-none focus:border-sky-400/60"
              />
              <button
                type="button"
                onClick={() => setShowKey((s) => !s)}
                className="absolute right-2.5 top-2.5 p-1 text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                aria-label={showKey ? 'Hide API key' : 'Show API key'}
              >
                {showKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed">
            Stored in <span className="font-mono text-[var(--text-primary)]">sessionStorage</span> only for this browser tab and cleared when the tab closes. Never written to <span className="font-mono">localStorage</span> or build env vars.
          </p>

          <div className="flex items-center justify-between gap-3 pt-1">
            {existing ? (
              <button
                type="button"
                onClick={handleClear}
                className="px-3.5 py-2 rounded-xl bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/20 text-rose-400 text-xs font-semibold flex items-center gap-1.5 transition"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Sign Out</span>
              </button>
            ) : (
              <span />
            )}

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={onClose}
                className="px-3.5 py-2 rounded-xl bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-xs font-semibold text-[var(--text-primary)] transition"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={!keyInput.trim()}
                className="px-4 py-2 rounded-xl prism-btn disabled:opacity-50 text-xs font-semibold transition"
              >
                Unlock Operator Views
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};

export default OperatorAuthModal;
