import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { LineChart, Lock, TrendingUp } from 'lucide-react';
import { api, isUnauthorizedError } from '../services/api';

const RetailIntelligencePage: React.FC = () => {
  const [granularity, setGranularity] = useState<'weekly' | 'daily'>('weekly');

  const summaryQuery = useQuery({
    queryKey: ['retail-summary'],
    queryFn: api.getRetailSummary,
    retry: false,
  });

  const trendQuery = useQuery({
    queryKey: ['retail-trend', granularity],
    queryFn: () => api.getRetailRevenueTrend(granularity),
    enabled: summaryQuery.isSuccess,
    retry: false,
  });

  if (summaryQuery.isLoading) {
    return (
      <div className="p-8 text-sm text-[var(--text-secondary)]">Loading retail intelligence summary...</div>
    );
  }

  if (summaryQuery.error && isUnauthorizedError(summaryQuery.error)) {
    return (
      <div className="p-4 lg:p-8 max-w-5xl mx-auto">
        <div className="p-6 rounded-2xl glass-panel space-y-3">
          <div className="flex items-center gap-2 text-amber-400 font-bold text-base">
            <Lock className="w-5 h-5" />
            <span>Operator Access Required</span>
          </div>
          <p className="text-sm text-[var(--text-secondary)]">
            UCI Online Retail II (UK online retailer, wholesale-heavy) analytics, RFM segmentation, Apriori basket rules, and demand forecasts require operator authentication through the API.
          </p>
          <p className="text-xs text-[var(--text-secondary)]">
            Anonymous sessions never receive customer-level records or synthetic dashboard numbers.
          </p>
        </div>
      </div>
    );
  }

  if (summaryQuery.error || !summaryQuery.data) {
    return (
      <div className="p-4 lg:p-8">
        <div className="p-6 rounded-2xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-sm">
          Could not load retail intelligence metrics from the API.
          <button
            type="button"
            onClick={() => summaryQuery.refetch()}
            className="ml-4 px-3 py-1.5 rounded-lg bg-rose-600 text-white text-xs font-semibold"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  const summary = summaryQuery.data;

  return (
    <div className="p-4 lg:p-8 space-y-6 max-w-7xl mx-auto">
      <div className="p-6 rounded-2xl glass-panel space-y-2">
        <h2 className="text-lg font-bold text-[var(--text-primary)] flex items-center gap-2">
          <LineChart className="w-5 h-5 text-indigo-400" />
          {summary.dataset}
        </h2>
        <p className="text-xs text-[var(--text-secondary)]">
          {summary.note} Europe/London local time; ~2 years of history provides only one yearly seasonality repeat.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-2xl glass-panel">
          <span className="text-xs text-[var(--text-secondary)]">Total Transaction Lines</span>
          <p className="text-2xl font-extrabold text-[var(--text-primary)] mt-1">{summary.total_lines.toLocaleString()}</p>
        </div>
        <div className="p-4 rounded-2xl glass-panel">
          <span className="text-xs text-[var(--text-secondary)]">Nominal Net Revenue (GBP)</span>
          <p className="text-2xl font-extrabold text-emerald-400 mt-1">
            £{summary.total_line_amount_gbp.toLocaleString(undefined, { maximumFractionDigits: 2 })}
          </p>
        </div>
        <div className="p-4 rounded-2xl glass-panel">
          <span className="text-xs text-[var(--text-secondary)]">Missing Customer ID Share</span>
          <p className="text-2xl font-extrabold text-amber-400 mt-1">
            {summary.null_customer_id_share !== null ? `${(summary.null_customer_id_share * 100).toFixed(2)}%` : '—'}
          </p>
        </div>
        <div className="p-4 rounded-2xl glass-panel">
          <span className="text-xs text-[var(--text-secondary)]">Date Window</span>
          <p className="text-xs font-mono text-[var(--text-primary)] mt-2">
            {summary.min_invoice_ts || '—'} → {summary.max_invoice_ts || '—'}
          </p>
        </div>
      </div>

      <div className="p-6 rounded-2xl glass-panel space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-emerald-400" />
            Revenue Trend (Gross vs Net of Returns, Nominal GBP)
          </h3>
          <div className="flex gap-2">
            {(['weekly', 'daily'] as const).map((g) => (
              <button
                key={g}
                type="button"
                onClick={() => setGranularity(g)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize ${
                  granularity === g ? 'bg-indigo-600 text-white' : 'bg-[var(--bg-input)] text-[var(--text-secondary)]'
                }`}
              >
                {g}
              </button>
            ))}
          </div>
        </div>

        {trendQuery.isLoading ? (
          <p className="text-xs text-[var(--text-secondary)]">Loading periods...</p>
        ) : trendQuery.data?.periods.length ? (
          <div className="overflow-x-auto max-h-72 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[var(--border-color)] text-[var(--text-secondary)]">
                  <th className="py-2 px-3">Period</th>
                  <th className="py-2 px-3">Gross (GBP)</th>
                  <th className="py-2 px-3">Net (GBP)</th>
                  <th className="py-2 px-3">Lines</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-color)]">
                {trendQuery.data.periods.slice(-20).map((p) => (
                  <tr key={p.period}>
                    <td className="py-2 px-3 font-mono">{p.period}</td>
                    <td className="py-2 px-3">£{p.gross_revenue_gbp.toLocaleString(undefined, { maximumFractionDigits: 2 })}</td>
                    <td className="py-2 px-3">£{p.net_revenue_gbp.toLocaleString(undefined, { maximumFractionDigits: 2 })}</td>
                    <td className="py-2 px-3">{p.lines.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-xs text-[var(--text-secondary)]">No retail transactions loaded in this database.</p>
        )}
      </div>
    </div>
  );
};

export default RetailIntelligencePage;
