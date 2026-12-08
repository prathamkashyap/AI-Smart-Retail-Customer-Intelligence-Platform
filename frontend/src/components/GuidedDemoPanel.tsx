import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowRight, ChevronLeft, ChevronRight, Sparkles, X } from 'lucide-react';
import type { TabId } from '../types/api';

interface TourStep {
  target: string;
  title: string;
  description: string;
}

const NEXT_MODULE_MAP: Record<TabId, { tab: TabId; label: string }> = {
  dashboard: { tab: 'sentiment', label: 'Explore Sentiment Analysis' },
  sentiment: { tab: 'chatbot', label: 'Explore FAQ Chatbot' },
  chatbot: { tab: 'product', label: 'Explore Product Classifier' },
  product: { tab: 'retail', label: 'Explore Retail Intelligence' },
  retail: { tab: 'face', label: 'Explore Customer Intelligence' },
  face: { tab: 'stats', label: 'Explore Analytics & Logs' },
  stats: { tab: 'dashboard', label: 'Back to Overview' },
};

const PAGE_TOURS: Record<TabId, TourStep[]> = {
  dashboard: [
    {
      target: 'overview-hero',
      title: 'Public Demo & Operator Mode',
      description:
        'Anonymous visitors can test NLP and FAQ demos without credentials. Use Operator Sign-In in the header to unlock live Postgres metrics.',
    },
    {
      target: 'overview-kpis',
      title: 'Live Health & Verified Benchmarks',
      description:
        'Shows live FastAPI component readiness alongside measured offline evaluation numbers from M3 and M4.',
    },
    {
      target: 'overview-modules',
      title: 'Interactive Module Directory',
      description:
        'Jump straight into any model or analytics view—each card shows its live readiness badge and verified metric summary.',
    },
  ],
  retail: [
    {
      target: 'retail-access',
      title: 'Operator-Gated Retail Analytics',
      description:
        'Customer-level UCI Online Retail II records are never exposed anonymously. Sign in with X-API-Key to query live Postgres endpoints.',
    },
    {
      target: 'retail-kpis',
      title: 'Corpus & Forecasting Totals',
      description:
        'Measured across 1,067,371 UK online/wholesale lines (2009–2011), 5,942 RFM customers, and 52-week rolling Ridge forecasts.',
    },
    {
      target: 'retail-charts',
      title: 'RFM Quintiles & Recommendation Lift',
      description:
        'Interactive Chart.js breakdown comparing customer value segments and CF-SVD (2× P@5 lift) against Popularity baselines.',
    },
  ],
  face: [
    {
      target: 'customer-status',
      title: 'Biometrics Permanently Retired',
      description:
        'Legacy facial-recognition routes return HTTP 410 Gone—no face encodings or biometric templates are stored in public builds.',
    },
    {
      target: 'customer-flow',
      title: 'Loyalty Code Check-In Flow',
      description:
        'Authorized operators record voluntary loyalty check-ins using validated customer codes via X-API-Key.',
    },
  ],
  product: [
    {
      target: 'product-upload',
      title: 'Upload, Camera, or Sample Presets',
      description:
        'Upload a product photo, capture a live frame via Use Camera, or pick a sample preset. Inference requires externally provisioned ONNX artifacts.',
    },
    {
      target: 'product-results',
      title: 'MobileNetV2 ONNX Classification',
      description:
        'Displays top predicted category, per-class probabilities, and OOD confidence threshold rejection (or offline benchmark summary when 503).',
    },
    {
      target: 'product-search',
      title: 'ABO Catalog Visual Search',
      description:
        'Ranks cosine-similar items from the Amazon Berkeley Objects catalog index when genuine vision artifacts are provisioned.',
    },
  ],
  sentiment: [
    {
      target: 'sentiment-input',
      title: 'Negation-Preserving Review Input',
      description:
        'Type any review or click a sample prompt—preprocessing preserves negations like "not good" instead of stripping them as stopwords.',
    },
    {
      target: 'sentiment-output',
      title: 'Polarity, Aspect Abstention & Tokens',
      description:
        'Inspect predicted sentiment, round-trip latency, cleaned tokens, and single-aspect sentiment (abstained when multiple aspects appear).',
    },
  ],
  chatbot: [
    {
      target: 'chatbot-feed',
      title: 'BM25 Citations & Multi-Turn Context',
      description:
        'Every answer cites a kb_id from the 50-entry store KB, carries over prior intent on short follow-ups, and abstains on out-of-domain queries.',
    },
    {
      target: 'chatbot-controls',
      title: 'Voice Input, Quick Prompts & Text',
      description:
        'Speak your question with the Web Speech API mic, tap a quick prompt, or type directly—with optional spoken replies in the top bar.',
    },
  ],
  stats: [
    {
      target: 'stats-header',
      title: 'Operator Prediction Logs & CSV Export',
      description:
        'Authorized requests log model predictions to Postgres, searchable by type/category and exportable to CSV.',
    },
  ],
};

interface GuidedDemoPanelProps {
  activeTab: TabId;
  onSelectTab?: (tab: TabId) => void;
  onClose: () => void;
}

interface SpotlightRect {
  top: number;
  left: number;
  width: number;
  height: number;
}

const GuidedDemoPanel: React.FC<GuidedDemoPanelProps> = ({ activeTab, onSelectTab, onClose }) => {
  const steps = PAGE_TOURS[activeTab] || PAGE_TOURS.dashboard;
  const [stepIndex, setStepIndex] = useState(0);
  const [rect, setRect] = useState<SpotlightRect | null>(null);
  const dialogRef = useRef<HTMLElement | null>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    setStepIndex(0);
  }, [activeTab]);

  // Save & restore focus + lock background scroll while walkthrough is open
  useEffect(() => {
    previousFocusRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    const focusTimer = window.setTimeout(() => {
      const firstBtn = dialogRef.current?.querySelector<HTMLElement>('button');
      firstBtn?.focus();
    }, 30);

    return () => {
      window.clearTimeout(focusTimer);
      document.body.style.overflow = prevOverflow;
      previousFocusRef.current?.focus();
    };
  }, []);

  const currentStep = steps[Math.min(stepIndex, steps.length - 1)];

  const measureTarget = useCallback(() => {
    if (!currentStep) return;
    const el = document.querySelector(`[data-tour="${currentStep.target}"]`);
    if (!el) {
      setRect(null);
      return;
    }
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) {
      setRect(null);
      return;
    }
    const pad = 8;
    setRect({
      top: Math.max(8, r.top - pad),
      left: Math.max(8, r.left - pad),
      width: Math.min(r.width + pad * 2, window.innerWidth - 16),
      height: r.height + pad * 2,
    });
  }, [currentStep]);

  useEffect(() => {
    const el = document.querySelector(`[data-tour="${currentStep?.target}"]`);
    if (el && typeof el.scrollIntoView === 'function') {
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    const timer = window.setTimeout(measureTarget, 120);
    window.addEventListener('resize', measureTarget);
    window.addEventListener('scroll', measureTarget, true);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('resize', measureTarget);
      window.removeEventListener('scroll', measureTarget, true);
    };
  }, [currentStep, measureTarget]);

  // Keyboard navigation: Esc to close, Tab/Shift+Tab focus trap inside dialog
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
        return;
      }
      if (e.key === 'Tab' && dialogRef.current) {
        const focusables = Array.from(
          dialogRef.current.querySelectorAll<HTMLElement>(
            'button:not([disabled]), [href], input:not([disabled]), [tabindex]:not([tabindex="-1"])'
          )
        );
        if (focusables.length === 0) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  const isLast = stepIndex >= steps.length - 1;
  const nextModule = NEXT_MODULE_MAP[activeTab];

  const cardWidth = typeof window !== 'undefined' ? Math.min(368, window.innerWidth - 32) : 368;
  const popoverStyle: React.CSSProperties =
    rect && typeof window !== 'undefined'
      ? {
          position: 'fixed',
          top:
            rect.top + rect.height + 240 < window.innerHeight
              ? rect.top + rect.height + 14
              : Math.max(16, Math.min(window.innerHeight - 250, rect.top - 220)),
          left: Math.min(Math.max(16, rect.left), Math.max(16, window.innerWidth - cardWidth - 16)),
          zIndex: 60,
        }
      : {
          position: 'fixed',
          top: '50%',
          left: '50%',
          transform: 'translate(-50%, -50%)',
          zIndex: 60,
        };

  return (
    <div className="fixed inset-0 z-50 pointer-events-auto" aria-label="Guided platform walkthrough">
      {/* Darkened backdrop blocking background clicks */}
      <div
        onClick={onClose}
        className="fixed inset-0 bg-black/70 pointer-events-auto"
        aria-hidden="true"
      />

      {rect && (
        <div
          aria-hidden="true"
          className="fixed rounded-2xl pointer-events-none transition-all duration-300"
          style={{
            top: rect.top,
            left: rect.left,
            width: rect.width,
            height: rect.height,
            boxShadow: '0 0 0 9999px rgba(3, 5, 10, 0.45)',
            border: '2px solid rgba(56, 189, 248, 0.9)',
          }}
        />
      )}

      {/* Floating tutorial card */}
      <section
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-label={currentStep.title}
        style={popoverStyle}
        className="w-[min(23rem,calc(100vw-2rem))] p-5 rounded-2xl glass-panel border border-white/20 shadow-2xl space-y-3"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-mono text-sky-400 font-semibold">
              <Sparkles className="w-3.5 h-3.5" />
              Step {stepIndex + 1} of {steps.length}
            </span>
            <h3 className="text-sm font-bold text-[var(--text-primary)]">{currentStep.title}</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded-lg hover:bg-white/10 text-[var(--text-secondary)]"
            aria-label="Close guided demo"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <p className="text-xs text-[var(--text-secondary)] leading-relaxed">{currentStep.description}</p>

        {isLast && onSelectTab && nextModule && (
          <button
            type="button"
            onClick={() => onSelectTab(nextModule.tab)}
            className="w-full px-3 py-2 rounded-xl bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-xs font-semibold text-sky-400 flex items-center justify-between transition"
          >
            <span>{nextModule.label}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        )}

        <div className="pt-2 border-t border-[var(--border-color)] flex items-center justify-between gap-2">
          <div className="flex items-center gap-1">
            {steps.map((s, idx) => (
              <span
                key={s.target}
                className={`h-1.5 rounded-full transition-all ${
                  idx === stepIndex ? 'w-5 bg-sky-400' : 'w-1.5 bg-white/20'
                }`}
              />
            ))}
          </div>

          <div className="flex items-center gap-2">
            {stepIndex > 0 && (
              <button
                type="button"
                onClick={() => setStepIndex((i) => Math.max(0, i - 1))}
                className="px-2.5 py-1.5 rounded-lg bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-xs font-semibold text-[var(--text-primary)] flex items-center gap-1"
              >
                <ChevronLeft className="w-3.5 h-3.5" /> Back
              </button>
            )}
            <button
              type="button"
              onClick={() => (isLast ? onClose() : setStepIndex((i) => i + 1))}
              className="px-3 py-1.5 rounded-lg prism-btn text-xs font-semibold flex items-center gap-1"
            >
              <span>{isLast ? 'Finish' : 'Next'}</span>
              {!isLast && <ChevronRight className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>
      </section>
    </div>
  );
};

export default GuidedDemoPanel;
