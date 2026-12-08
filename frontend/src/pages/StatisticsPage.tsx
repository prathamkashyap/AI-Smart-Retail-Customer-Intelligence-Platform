import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { BarChart3, Download, Filter, KeyRound, Lock, Search } from 'lucide-react';
import { api, getOperatorKey, isUnauthorizedError } from '../services/api';

const PAGE_SIZE = 50;

interface StatisticsPageProps {
  onOpenOperatorAuth?: () => void;
}

const StatisticsPage: React.FC<StatisticsPageProps> = ({ onOpenOperatorAuth }) => {
  const [offset, setOffset] = useState(0);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterType, setFilterType] = useState('ALL');
  const operatorUnlocked = Boolean(getOperatorKey());

  const { data, isLoading, error } = useQuery({
    queryKey: ['prediction-logs', PAGE_SIZE, offset, operatorUnlocked],
    queryFn: () => api.getLogs(PAGE_SIZE, offset),
    enabled: operatorUnlocked,
    retry: false,
  });

  const isUnauthorized = !operatorUnlocked || (error ? isUnauthorizedError(error) : false);
  const logs = isUnauthorized ? [] : data?.items || [];
  const page = data?.page || { limit: PAGE_SIZE, offset, total: 0 };

  const filteredLogs = logs.filter((log) => {
    const matchesSearch =
      (log.prediction_type || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (log.category || '').toLowerCase().includes(searchTerm.toLowerCase());
    if (filterType === 'ALL') return matchesSearch;
    return matchesSearch && log.prediction_type === filterType;
  });

  const exportCSV = () => {
    if (!filteredLogs.length) return;
    const headers = ['ID', 'Prediction Type', 'Category/Outcome', 'Confidence', 'Created At'];
    const rows = filteredLogs.map((l) => [
      l.id,
      l.prediction_type,
      l.category,
      `${Math.round(l.confidence * 100)}%`,
      l.created_at,
    ]);
    const csvContent =
      'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map((e) => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `smart_retail_analytics_${Date.now()}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="p-4 lg:p-8 space-y-6 max-w-7xl mx-auto">
      <div
        data-tour="stats-header"
        className="p-6 rounded-2xl glass-panel border-l-2 border-l-sky-400/70 flex flex-col md:flex-row md:items-center justify-between gap-4"
      >
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-emerald-400" />
            System Prediction Logs &amp; Historical Analytics
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Historical predictions from authorized requests.
          </p>
        </div>
        <button
          type="button"
          onClick={exportCSV}
          disabled={filteredLogs.length === 0}
          className="px-4 py-2.5 prism-btn disabled:opacity-45 font-bold text-xs rounded-xl flex items-center gap-2 transition shrink-0"
        >
          <Download className="w-4 h-4" /> Export CSV Report
        </button>
      </div>

      {isUnauthorized && (
        <div className="p-5 rounded-2xl glass-panel flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex items-center gap-2 text-amber-400 font-bold text-sm">
              <Lock className="w-4 h-4 shrink-0" />
              <span>Operator Access Required for Stored Prediction Logs</span>
            </div>
            <p className="text-xs text-[var(--text-secondary)] leading-relaxed max-w-3xl">
              Public demo submissions stay stateless and are never written to the database. Authorized{' '}
              <span className="font-mono text-[var(--text-primary)]">X-API-Key</span> requests log model type,
              predicted category, confidence score, and UTC timestamp to PostgreSQL with one-click CSV export.
            </p>
          </div>
          {onOpenOperatorAuth && (
            <button
              type="button"
              onClick={onOpenOperatorAuth}
              className="px-4 py-2.5 rounded-xl prism-btn text-xs font-semibold flex items-center gap-2 transition shrink-0 self-start lg:self-center"
            >
              <KeyRound className="w-3.5 h-3.5" />
              <span>Operator Sign-In</span>
            </button>
          )}
        </div>
      )}

      {error && !isUnauthorized && (
        <div className="px-4 py-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-xs text-rose-400">
          Could not load prediction logs from the API.
        </div>
      )}

      <div className="p-6 rounded-2xl glass-panel space-y-6">
        <div className="flex flex-col md:flex-row gap-4 justify-between items-center">
          <div className="relative w-full md:w-80">
            <Search className="w-4 h-4 text-[var(--text-secondary)] absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search category or type..."
              className="w-full pl-10 pr-4 py-2.5 bg-[var(--bg-input)] border border-[var(--border-color)] rounded-xl text-xs text-[var(--text-primary)] placeholder-[var(--text-secondary)] focus:outline-none focus:border-sky-400/60"
            />
          </div>

          <div className="flex items-center gap-2 overflow-x-auto w-full md:w-auto">
            <span className="text-xs text-[var(--text-secondary)] font-semibold mr-1 flex items-center gap-1">
              <Filter className="w-3.5 h-3.5 text-sky-400" /> Filter:
            </span>
            {[
              { id: 'ALL', label: 'All Predictions' },
              { id: 'product_classification', label: 'Product CV' },
              { id: 'sentiment_analysis', label: 'Sentiment NLP' },
              { id: 'chatbot_intent', label: 'Chatbot' },
            ].map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => setFilterType(f.id)}
                className={`px-3 py-1.5 rounded-xl text-xs font-medium transition ${
                  filterType === f.id
                    ? 'prism-active text-[var(--text-primary)] font-bold'
                    : 'bg-[var(--bg-input)] border border-transparent text-[var(--text-secondary)] hover:opacity-80'
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border-color)] text-[var(--text-secondary)] uppercase tracking-wider font-semibold">
                <th className="py-3 px-4">ID</th>
                <th className="py-3 px-4">Prediction Model</th>
                <th className="py-3 px-4">Result / Category</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-color)] text-[var(--text-primary)]">
              {isUnauthorized ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-[var(--text-secondary)]">
                    No prediction logs available. Sign in with an Operator Key in the header to view stored records.
                  </td>
                </tr>
              ) : isLoading ? (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-[var(--text-secondary)]">
                    Loading prediction log database...
                  </td>
                </tr>
              ) : filteredLogs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-[var(--text-secondary)]">
                    No prediction records match your query filter.
                  </td>
                </tr>
              ) : (
                filteredLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-[var(--bg-input)]">
                    <td className="py-3 px-4 font-mono text-[var(--text-secondary)]">#{log.id}</td>
                    <td className="py-3 px-4">
                      <span className="px-2.5 py-1 rounded-lg bg-[var(--bg-input)] border border-[var(--border-color)] font-mono text-indigo-400">
                        {log.prediction_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-bold text-[var(--text-primary)]">{log.category}</td>
                    <td className="py-3 px-4">
                      <span className="text-emerald-400 font-semibold">{Math.round(log.confidence * 100)}%</span>
                    </td>
                    <td className="py-3 px-4 text-[var(--text-secondary)]">{log.created_at}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {!isUnauthorized && !isLoading && page.total > page.limit && (
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)]">
            <span>
              Showing {page.offset + 1}–{Math.min(page.offset + page.limit, page.total)} of {page.total}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setOffset(Math.max(0, page.offset - page.limit))}
                disabled={page.offset === 0}
                className="px-3 py-1.5 rounded-lg bg-[var(--bg-input)] disabled:opacity-40"
              >
                Previous
              </button>
              <button
                type="button"
                onClick={() => setOffset(page.offset + page.limit)}
                disabled={page.offset + page.limit >= page.total}
                className="px-3 py-1.5 rounded-lg bg-[var(--bg-input)] disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default StatisticsPage;
