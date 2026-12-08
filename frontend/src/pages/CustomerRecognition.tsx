import React from 'react';
import { KeyRound, ShieldCheck, ShieldOff } from 'lucide-react';

const CustomerRecognition: React.FC = () => (
  <div className="p-4 lg:p-8 max-w-7xl mx-auto space-y-6">
    <div data-tour="customer-status" className="p-6 rounded-2xl glass-panel space-y-2">
      <div className="flex items-center gap-2 text-amber-400 font-bold text-base">
        <ShieldOff className="w-5 h-5" />
        <h2 className="text-lg text-[var(--text-primary)]">Customer biometrics are disabled</h2>
      </div>
      <p className="text-sm text-[var(--text-secondary)]">
        Voluntary loyalty check-ins use validated customer codes and require an authorized operator API request.
      </p>
    </div>

    <div data-tour="customer-flow" className="grid grid-cols-1 md:grid-cols-2 gap-6">
      <div className="p-6 rounded-2xl glass-panel space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>Privacy-First Architecture</span>
        </div>
        <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
          Legacy facial-recognition enrollment and identification routes were permanently retired and return{' '}
          <span className="font-mono text-[var(--text-primary)]">HTTP 410 Gone</span>. No face encodings or biometric
          vectors are stored or processed in public builds.
        </p>
        <div className="pt-2 border-t border-[var(--border-color)] flex flex-wrap gap-2 text-[11px] font-mono">
          <span className="px-2.5 py-1 rounded-lg bg-rose-500/10 text-rose-400 border border-rose-500/20">
            Biometrics: 410 Gone
          </span>
          <span className="px-2.5 py-1 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            Zero PII in public UI
          </span>
        </div>
      </div>

      <div className="p-6 rounded-2xl glass-panel space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
          <KeyRound className="w-4 h-4 text-sky-400" />
          <span>Operator Loyalty Check-In Flow</span>
        </div>
        <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
          Authorized store operators authenticate via <span className="font-mono text-[var(--text-primary)]">X-API-Key</span>{' '}
          to record voluntary loyalty check-ins using validated customer codes—feeding visit counts without storing biometric data.
        </p>
        <div className="p-3 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] font-mono text-[11px] text-[var(--text-secondary)] space-y-1">
          <div><span className="text-sky-400">Header:</span> X-API-Key: &lt;operator-key&gt;</div>
          <div><span className="text-emerald-400">Input:</span> Validated voluntary customer code</div>
        </div>
      </div>
    </div>
  </div>
);

export default CustomerRecognition;
