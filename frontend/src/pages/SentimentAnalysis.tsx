import React, { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { Frown, Meh, MessageSquareHeart, Send, Smile, Sparkles } from 'lucide-react';
import { api, getApiErrorMessage } from '../services/api';
import type { HealthResponse, SentimentResponse } from '../types/api';

const SAMPLE_PROMPTS = [
  'This retail product is amazing and top quality! 5 stars!',
  'The product is not good at all, packaging arrived damaged.',
  'The package arrived on time. Standard product as expected.',
];

interface SentimentAnalysisProps {
  health?: HealthResponse;
}

const SentimentAnalysis: React.FC<SentimentAnalysisProps> = ({ health }) => {
  const [inputText, setInputText] = useState('');

  const mutation = useMutation<{ data: SentimentResponse; latencyMs: number }, Error, string>({
    mutationFn: async (text: string) => {
      const t0 = performance.now();
      const data = await api.analyzeSentiment(text);
      return { data, latencyMs: Math.max(1, Math.round(performance.now() - t0)) };
    },
  });

  const handleAnalyze = (textToSubmit?: string) => {
    const text = (textToSubmit ?? inputText).trim();
    if (!text) return;
    mutation.mutate(text);
  };

  const getSentimentBadge = (sentiment: string) => {
    if (sentiment === 'Positive') {
      return (
        <span className="px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-xs font-bold flex items-center gap-1.5">
          <Smile className="w-4 h-4" /> Positive
        </span>
      );
    }
    if (sentiment === 'Negative') {
      return (
        <span className="px-3 py-1 rounded-full bg-rose-500/10 text-rose-400 border border-rose-500/30 text-xs font-bold flex items-center gap-1.5">
          <Frown className="w-4 h-4" /> Negative
        </span>
      );
    }
    return (
      <span className="px-3 py-1 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/30 text-xs font-bold flex items-center gap-1.5">
        <Meh className="w-4 h-4" /> Neutral
      </span>
    );
  };

  const result = mutation.data?.data;
  const latencyMs = mutation.data?.latencyMs;
  const errorMessage = mutation.error
    ? getApiErrorMessage(mutation.error, 'Failed to analyze text sentiment.')
    : null;
  const sentimentReady = health?.components?.sentiment_model;

  return (
    <div className="p-4 lg:p-8 space-y-8 max-w-7xl mx-auto">
      <div className="p-6 rounded-2xl glass-panel relative overflow-hidden">
        <div className="prism-hairline absolute top-0 left-0 right-0" />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl font-bold text-[var(--text-primary)] flex items-center gap-2">
            <MessageSquareHeart className="w-6 h-6 text-sky-400" />
            Customer Review Sentiment Analysis (TF-IDF + Logistic Regression)
          </h2>
          {typeof sentimentReady === 'boolean' && (
            <span
              className={`px-2.5 py-1 rounded-lg text-xs font-mono ${
                sentimentReady
                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                  : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
              }`}
            >
              sentiment: {sentimentReady ? 'ready' : 'unavailable (503)'}
            </span>
          )}
        </div>
        <p className="text-xs text-[var(--text-secondary)] mt-1 max-w-2xl">
          Negation-preserving TF-IDF classifier trained on Amazon Reviews 2023 (research-only attribution), plus aspect-mention detection with abstention.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div data-tour="sentiment-input" className="p-6 rounded-2xl glass-panel space-y-6">
          <h3 className="text-base font-bold text-[var(--text-primary)]">Submit Customer Feedback</h3>

          <div className="space-y-3">
            <textarea
              rows={5}
              maxLength={4000}
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="Enter customer review text here..."
              className="w-full p-4 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] text-[var(--text-primary)] placeholder-[var(--text-secondary)] focus:outline-none focus:border-sky-500 text-sm transition"
            />
            <button
              type="button"
              onClick={() => handleAnalyze()}
              disabled={mutation.isPending || !inputText.trim()}
              className="w-full py-3 prism-btn disabled:opacity-50 font-bold text-sm rounded-xl flex items-center justify-center gap-2 transition"
            >
              {mutation.isPending ? (
                'Analyzing Tokens & Model Probs...'
              ) : (
                <>
                  <Send className="w-4 h-4" /> Analyze Sentiment
                </>
              )}
            </button>
          </div>

          <div className="space-y-2 pt-2 border-t border-[var(--border-color)]">
            <span className="text-xs font-semibold text-[var(--text-secondary)] flex items-center gap-1">
              <Sparkles className="w-3.5 h-3.5 text-sky-400" /> Try a sample (no credentials needed):
            </span>
            <div className="space-y-2">
              {SAMPLE_PROMPTS.map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => {
                    setInputText(p);
                    handleAnalyze(p);
                  }}
                  className="w-full text-left p-3 rounded-xl bg-[var(--bg-input)] hover:opacity-80 border border-[var(--border-color)] text-xs text-[var(--text-primary)] transition"
                >
                  &quot;{p}&quot;
                </button>
              ))}
            </div>
          </div>

          {errorMessage && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs">
              {errorMessage}
            </div>
          )}
        </div>

        <div className="space-y-6">
          <div data-tour="sentiment-output" className="p-6 rounded-2xl glass-panel space-y-4">
            <h3 className="text-base font-bold text-[var(--text-primary)]">Sentiment Output</h3>

            {result ? (
              <div className="space-y-6">
                <div className="p-5 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] flex items-center justify-between">
                  <div>
                    <span className="text-xs text-[var(--text-secondary)] font-semibold uppercase tracking-wider block">
                      Predicted Sentiment
                    </span>
                    <div className="mt-1.5">{getSentimentBadge(result.sentiment)}</div>
                  </div>
                  <div className="text-right">
                    <span className="text-xs text-[var(--text-secondary)] block">Confidence Score</span>
                    <span className="text-xl font-extrabold text-sky-400">
                      {Math.round(result.confidence * 100)}%
                    </span>
                    {typeof latencyMs === 'number' && (
                      <span className="block text-[10px] font-mono text-[var(--text-secondary)] mt-0.5">
                        {latencyMs} ms round-trip
                      </span>
                    )}
                  </div>
                </div>

                {result.aspects && result.aspects.length > 0 && (
                  <div className="space-y-2">
                    <span className="text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider block">
                      Aspect Mentions ({result.aspects.length})
                    </span>
                    <div className="flex flex-wrap gap-2 p-3 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)]">
                      {result.aspects.map((a, idx) => (
                        <span
                          key={`${a.aspect}-${idx}`}
                          className="px-2.5 py-1 rounded-lg bg-purple-500/10 border border-purple-500/20 text-purple-300 font-mono text-xs"
                        >
                          {a.aspect}
                          {a.aspect_sentiment ? `: ${a.aspect_sentiment}` : ' (unlabelled)'}
                        </span>
                      ))}
                    </div>
                    <p className="text-[10px] text-[var(--text-secondary)]">
                      Aspect sentiment is shown only when a single aspect is detected; otherwise it is abstained (unlabelled).
                    </p>
                  </div>
                )}

                <div className="space-y-2">
                  <span className="text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider block">
                    Cleaned Tokens ({result.clean_tokens.length})
                  </span>
                  <div className="flex flex-wrap gap-2 p-3 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)]">
                    {result.clean_tokens.map((tok, idx) => (
                      <span
                        key={`${tok}-${idx}`}
                        className="px-2.5 py-1 rounded-lg bg-sky-500/10 border border-sky-500/20 text-sky-400 font-mono text-xs"
                      >
                        {tok}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="p-8 text-center text-[var(--text-secondary)] text-xs border border-dashed border-[var(--border-color)] rounded-xl">
                Enter feedback text or pick a sample on the left to view sentiment classification results.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SentimentAnalysis;
