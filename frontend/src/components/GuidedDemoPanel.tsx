import React from 'react';
import { ArrowRight, Lock, Sparkles, X } from 'lucide-react';
import type { TabId } from '../types/api';

interface GuidedDemoPanelProps {
  onSelectTab: (tab: TabId) => void;
  onClose: () => void;
}

const STEPS: Array<{
  title: string;
  desc: string;
  tab: TabId;
  access: 'Public Demo (No Credentials)' | 'Operator API Key Required';
}> = [
  {
    title: '1. Visual Product Search',
    desc: 'Use the in-browser sample PNG presets or upload an image to test MobileNetV2 ONNX classification & ABO catalog matching.',
    tab: 'product',
    access: 'Public Demo (No Credentials)',
  },
  {
    title: '2. Review Sentiment & Negation',
    desc: 'Test negation-preserving TF-IDF sentiment and single-aspect abstention with one-click sample reviews.',
    tab: 'sentiment',
    access: 'Public Demo (No Credentials)',
  },
  {
    title: '3. BM25 FAQ Assistant',
    desc: 'Ask store policy questions and inspect kb_id citations or explicit abstention when evidence is insufficient.',
    tab: 'chatbot',
    access: 'Public Demo (No Credentials)',
  },
  {
    title: '4. Retail Intelligence & Logs',
    desc: 'Operator-only UCI Online Retail II analytics, RFM/K-means, Apriori, forecasting, and prediction logs return HTTP 401 anonymously.',
    tab: 'retail',
    access: 'Operator API Key Required',
  },
];

const GuidedDemoPanel: React.FC<GuidedDemoPanelProps> = ({ onSelectTab, onClose }) => {
  return (
    <section
      aria-label="Guided platform walkthrough"
      className="mx-4 lg:mx-8 mt-6 p-5 rounded-2xl glass-panel border border-indigo-500/30 bg-gradient-to-r from-indigo-950/30 via-purple-950/20 to-transparent"
    >
      <div className="flex items-start justify-between gap-4 mb-4">
        <div>
          <h3 className="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-indigo-400" />
            Guided Demo Walkthrough
          </h3>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Public demos run without credentials and never persist anonymous submissions. Stored analytics require operator authorization.
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="p-1.5 rounded-lg hover:bg-slate-500/20 text-[var(--text-secondary)]"
          aria-label="Close guided demo"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
        {STEPS.map((step) => {
          const isOperator = step.access === 'Operator API Key Required';
          return (
            <button
              key={step.tab}
              type="button"
              onClick={() => onSelectTab(step.tab)}
              className="text-left p-3.5 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] hover:border-indigo-500/50 transition flex flex-col justify-between gap-2"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-[var(--text-primary)]">{step.title}</span>
                  <ArrowRight className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
                </div>
                <p className="text-[11px] text-[var(--text-secondary)] mt-1.5 leading-relaxed">{step.desc}</p>
              </div>
              <span
                className={`inline-flex items-center gap-1 text-[10px] font-mono w-fit px-2 py-0.5 rounded ${
                  isOperator
                    ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                    : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                }`}
              >
                {isOperator && <Lock className="w-2.5 h-2.5" />}
                {step.access}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
};

export default GuidedDemoPanel;
