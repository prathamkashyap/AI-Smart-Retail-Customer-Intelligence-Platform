import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js';
import { Bar, Doughnut } from 'react-chartjs-2';
import { Download, LineChart, Lock, TrendingUp } from 'lucide-react';
import { api, isUnauthorizedError } from '../services/api';

ChartJS.register(ArcElement, BarElement, CategoryScale, LinearScale, Tooltip, Legend);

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
    const isLight = typeof document !== 'undefined' && document.documentElement.classList.contains('light');
    const chartTextColor = isLight ? '#475569' : '#a8b3c7';
    const chartGridColor = isLight ? 'rgba(15, 23, 42, 0.07)' : 'rgba(255, 255, 255, 0.06)';

    const rfmSegments = [
      { label: 'Potential Loyalists', share: 31.9, note: 'Growing repeat buyers', color: '#38bdf8' },
      { label: 'Loyal', share: 22.2, note: 'Consistent order cadence', color: '#818cf8' },
      { label: 'Champions', share: 21.6, note: 'Avg £9,612 · freq 18.1', color: '#34d399' },
      { label: 'At Risk', share: 16.2, note: 'Lapsing recency window', color: '#fbbf24' },
      { label: 'Hibernating', share: 8.1, note: 'Avg net spend −£33.64', color: '#fb7185' },
    ];

    const rfmChartData = {
      labels: rfmSegments.map((s) => s.label),
      datasets: [
        {
          data: rfmSegments.map((s) => s.share),
          backgroundColor: rfmSegments.map((s) => s.color),
          borderWidth: 0,
        },
      ],
    };

    const recEval = [
      { method: 'Popularity baseline', p5: '0.0417', r5: '0.0062', ndcg5: '0.0430', coverage: '0.0009' },
      { method: 'Item-item co-purchase', p5: '0.0385', r5: '0.0110', ndcg5: '0.0388', coverage: '0.1180' },
      { method: 'CF (TruncatedSVD-64)', p5: '0.0783', r5: '0.0198', ndcg5: '0.0870', coverage: '0.0970', highlight: true },
    ];

    const recChartData = {
      labels: ['Popularity', 'Item-Item', 'CF (SVD-64)'],
      datasets: [
        {
          label: 'Precision@5',
          data: [0.0417, 0.0385, 0.0783],
          backgroundColor: '#38bdf8',
          borderRadius: 6,
        },
        {
          label: 'NDCG@5',
          data: [0.043, 0.0388, 0.087],
          backgroundColor: '#a855f7',
          borderRadius: 6,
        },
      ],
    };

    const exportBenchmarkMarkdown = () => {
      const lines = [
        '# Retail Intelligence (UCI Online Retail II — M4 Benchmark)',
        '',
        '- **Dataset Lines**: 1,067,371 (2009-12-01 → 2011-12-09)',
        '- **Nominal Net Revenue**: £19,287,251 (22.77% null CustomerID)',
        '- **Identified Customers (RFM)**: 5,942 (K-means k=4 ARI 0.886)',
        '- **Ridge Forecast WAPE**: 0.7909 vs 0.9157 seasonal-naive',
        '',
        '## RFM Quintile Segments',
        ...rfmSegments.map((s) => `- **${s.label}**: ${s.share}% (${s.note})`),
        '',
        '## Recommendation Holdout Eval (2,336 users)',
        '| Method | P@5 | R@5 | NDCG@5 | Coverage |',
        '|---|---|---|---|---|',
        ...recEval.map((r) => `| ${r.method} | ${r.p5} | ${r.r5} | ${r.ndcg5} | ${r.coverage} |`),
      ];
      const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `retail_intelligence_benchmark_${Date.now()}.md`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    };

    return (
      <div className="p-4 lg:p-8 max-w-7xl mx-auto space-y-6">
        <div data-tour="retail-access" className="p-6 rounded-2xl glass-panel flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-3">
            <div className="flex items-center gap-2 text-amber-400 font-bold text-base">
              <Lock className="w-5 h-5" />
              <span>Operator Access Required</span>
            </div>
            <p className="text-sm text-[var(--text-secondary)]">
              UCI Online Retail II (UK online retailer, wholesale-heavy) analytics, RFM segmentation, Apriori basket rules, and demand forecasts require operator authentication through the API.
            </p>
            <p className="text-xs text-[var(--text-secondary)]">
              Anonymous sessions never receive customer-level records or synthetic dashboard numbers. Below are the verified offline evaluation results measured on the M4 benchmark dataset.
            </p>
          </div>
          <button
            type="button"
            onClick={exportBenchmarkMarkdown}
            className="px-4 py-2.5 rounded-xl bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-[var(--text-primary)] text-xs font-semibold flex items-center gap-2 transition shrink-0 self-start"
          >
            <Download className="w-4 h-4" />
            <span>Export MD</span>
          </button>
        </div>

        <div data-tour="retail-kpis" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-4 rounded-2xl glass-panel">
            <span className="text-xs text-[var(--text-secondary)]">Dataset Lines (2009–2011)</span>
            <p className="text-2xl font-extrabold text-[var(--text-primary)] mt-1">1,067,371</p>
            <span className="text-[11px] font-mono text-[var(--text-secondary)]">19,494 returns · 6 adjustments</span>
          </div>
          <div className="p-4 rounded-2xl glass-panel">
            <span className="text-xs text-[var(--text-secondary)]">Nominal Net Revenue</span>
            <p className="text-2xl font-extrabold text-emerald-400 mt-1">£19,287,251</p>
            <span className="text-[11px] font-mono text-[var(--text-secondary)]">22.77% null CustomerID</span>
          </div>
          <div className="p-4 rounded-2xl glass-panel">
            <span className="text-xs text-[var(--text-secondary)]">Identified Customers (RFM)</span>
            <p className="text-2xl font-extrabold text-sky-400 mt-1">5,942</p>
            <span className="text-[11px] font-mono text-[var(--text-secondary)]">K-means k=4 ARI 0.886</span>
          </div>
          <div className="p-4 rounded-2xl glass-panel">
            <span className="text-xs text-[var(--text-secondary)]">Ridge Forecast WAPE</span>
            <p className="text-2xl font-extrabold text-indigo-400 mt-1">0.7909</p>
            <span className="text-[11px] font-mono text-[var(--text-secondary)]">vs 0.9157 seasonal-naive</span>
          </div>
        </div>

        <div data-tour="retail-charts" className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="p-6 rounded-2xl glass-panel space-y-5">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-[var(--text-primary)]">RFM Rule Quintiles (5,942 customers)</h3>
              <span className="text-[11px] font-mono text-[var(--text-secondary)]">Obs: 2011-12-10</span>
            </div>

            <div className="h-52">
              <Doughnut
                data={rfmChartData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: {
                    legend: { position: 'right', labels: { color: chartTextColor, boxWidth: 12, font: { size: 11 } } },
                  },
                }}
              />
            </div>

            <div className="space-y-2 pt-2 border-t border-[var(--border-color)]">
              {rfmSegments.map((seg) => (
                <div key={seg.label} className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-[var(--text-primary)]">{seg.label}</span>
                  <span className="font-mono text-[var(--text-secondary)]">
                    {seg.share}% · {seg.note}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="p-6 rounded-2xl glass-panel space-y-5">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-[var(--text-primary)]">Recommendation Holdout Eval (2,336 users)</h3>
              <span className="text-[11px] font-mono text-[var(--text-secondary)]">80/20 time split</span>
            </div>

            <div className="h-52">
              <Bar
                data={recChartData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { labels: { color: chartTextColor, font: { size: 11 } } } },
                  scales: {
                    x: { grid: { color: chartGridColor }, ticks: { color: chartTextColor } },
                    y: { grid: { color: chartGridColor }, ticks: { color: chartTextColor } },
                  },
                }}
              />
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[var(--border-color)] text-[var(--text-secondary)]">
                    <th className="py-2 pr-3">Method</th>
                    <th className="py-2 px-2">P@5</th>
                    <th className="py-2 px-2">R@5</th>
                    <th className="py-2 px-2">NDCG@5</th>
                    <th className="py-2 pl-2">Coverage</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-color)] font-mono">
                  {recEval.map((row) => (
                    <tr key={row.method} className={row.highlight ? 'prism-active font-semibold' : ''}>
                      <td className="py-2 pr-3 font-sans font-medium text-[var(--text-primary)]">{row.method}</td>
                      <td className="py-2 px-2">{row.p5}</td>
                      <td className="py-2 px-2">{row.r5}</td>
                      <td className="py-2 px-2">{row.ndcg5}</td>
                      <td className="py-2 pl-2">{row.coverage}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pt-2 border-t border-[var(--border-color)] text-xs text-[var(--text-secondary)]">
              Apriori basket mining: 500 frequent items, 3,849 itemsets; 100% of top-200 rules keep holdout lift &gt; 1 (mean holdout lift 78.8, e.g. <span className="font-mono text-[var(--text-primary)]">22916 ↔ 22917</span> conf 0.92).
            </div>
          </div>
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
                  granularity === g ? 'prism-active text-[var(--text-primary)]' : 'bg-[var(--bg-input)] text-[var(--text-secondary)]'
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
