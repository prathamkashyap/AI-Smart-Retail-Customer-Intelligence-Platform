import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip,
} from 'chart.js';
import { Bar, Doughnut, Line } from 'react-chartjs-2';
import { Calendar, Smile, UserCheck, Users, UserX } from 'lucide-react';
import StatCard from '../components/StatCard';
import { api, isUnauthorizedError } from '../services/api';
import type { HealthResponse, TabId } from '../types/api';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

export interface DashboardProps {
  startDate: string;
  endDate: string;
  onChangeDates: (startDate: string, endDate: string) => void;
  onSelectTab: (tab: TabId) => void;
  health?: HealthResponse;
}

const Dashboard: React.FC<DashboardProps> = ({
  startDate,
  endDate,
  onChangeDates,
  onSelectTab,
  health,
}) => {
  const {
    data: stats,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['dashboard-stats', startDate, endDate],
    queryFn: () => api.getDashboardStats({ startDate: startDate || undefined, endDate: endDate || undefined }),
    retry: false,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[70vh]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin" />
          <p className="text-sm text-[var(--text-secondary)] font-medium">Loading Smart Analytics Dashboard...</p>
        </div>
      </div>
    );
  }

  if (error && isUnauthorizedError(error)) {
    return (
      <div className="p-4 lg:p-8 max-w-5xl mx-auto space-y-6">
        <div className="p-6 rounded-2xl glass-panel space-y-4">
          <h2 className="font-bold text-lg text-[var(--text-primary)]">Explore the retail demos</h2>
          <p className="text-sm text-[var(--text-secondary)]">
            Try product classification, review sentiment, or store FAQs from the sidebar.
            Stored analytics require operator access through the API.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <button
              type="button"
              onClick={() => onSelectTab('product')}
              className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold transition"
            >
              Try Product Classifier
            </button>
            <button
              type="button"
              onClick={() => onSelectTab('sentiment')}
              className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold transition"
            >
              Try Sentiment Analysis
            </button>
            <button
              type="button"
              onClick={() => onSelectTab('chatbot')}
              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition"
            >
              Try FAQ Chatbot
            </button>
          </div>
        </div>

        {health?.components && (
          <div className="p-5 rounded-2xl glass-panel space-y-3">
            <h3 className="text-sm font-bold text-[var(--text-primary)]">Live Model Availability</h3>
            <div className="flex flex-wrap gap-2">
              {Object.entries(health.components).map(([name, ready]) => (
                <span
                  key={name}
                  className={`px-3 py-1 rounded-lg text-xs font-mono ${
                    ready
                      ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                      : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                  }`}
                >
                  {name}: {ready ? 'available' : 'unavailable (503)'}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="p-4 lg:p-8">
        <div className="p-6 rounded-2xl bg-rose-500/10 border border-rose-500/20 text-rose-400">
          <h3 className="font-bold text-lg">Connection Error</h3>
          <p className="text-sm mt-1">Could not load analytics from the API.</p>
          <button
            type="button"
            onClick={() => refetch()}
            className="mt-4 px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white font-semibold text-xs rounded-xl transition"
          >
            Retry Connection
          </button>
        </div>
      </div>
    );
  }

  const isLight = document.documentElement.classList.contains('light');
  const chartTextColor = isLight ? '#475569' : '#94a3b8';
  const chartGridColor = isLight ? 'rgba(15, 23, 42, 0.06)' : 'rgba(255, 255, 255, 0.05)';

  const lineChartData = {
    labels: stats.daily_visits.map((d) => d.date),
    datasets: [
      {
        label: 'Total Visits',
        data: stats.daily_visits.map((d) => d.visits),
        borderColor: '#6366f1',
        backgroundColor: 'rgba(99, 102, 241, 0.15)',
        fill: true,
        tension: 0.4,
      },
      {
        label: 'Returning Customers',
        data: stats.daily_visits.map((d) => d.returning),
        borderColor: '#10b981',
        backgroundColor: 'rgba(16, 185, 129, 0.05)',
        fill: true,
        tension: 0.4,
      },
    ],
  };

  const doughnutChartData = {
    labels: ['Positive', 'Neutral', 'Negative'],
    datasets: [
      {
        data: [
          stats.sentiment_distribution.positive,
          stats.sentiment_distribution.neutral,
          stats.sentiment_distribution.negative,
        ],
        backgroundColor: ['#10b981', '#3b82f6', '#f43f5e'],
        borderWidth: 0,
      },
    ],
  };

  const barChartData = {
    labels: Object.keys(stats.top_product_categories),
    datasets: [
      {
        label: 'Classified Items',
        data: Object.values(stats.top_product_categories),
        backgroundColor: ['#818cf8', '#6366f1', '#4f46e5', '#4338ca', '#3730a3'],
        borderRadius: 8,
      },
    ],
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: { color: chartTextColor, font: { family: 'sans-serif', size: 12 } },
      },
    },
    scales: {
      x: { grid: { color: chartGridColor }, ticks: { color: chartTextColor } },
      y: { grid: { color: chartGridColor }, ticks: { color: chartTextColor } },
    },
  };

  return (
    <div className="p-4 lg:p-8 space-y-6 max-w-7xl mx-auto">
      <div className="p-4 rounded-2xl glass-panel flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2 text-xs font-semibold text-[var(--text-secondary)]">
          <Calendar className="w-4 h-4 text-indigo-400" />
          <span>Date Filter (UTC)</span>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <label className="text-xs text-[var(--text-secondary)] flex items-center gap-1.5">
            <span>From</span>
            <input
              type="date"
              value={startDate}
              onChange={(e) => onChangeDates(e.target.value, endDate)}
              className="px-2.5 py-1.5 rounded-lg bg-[var(--bg-input)] border border-[var(--border-color)] text-[var(--text-primary)] text-xs"
            />
          </label>
          <label className="text-xs text-[var(--text-secondary)] flex items-center gap-1.5">
            <span>To</span>
            <input
              type="date"
              value={endDate}
              onChange={(e) => onChangeDates(startDate, e.target.value)}
              className="px-2.5 py-1.5 rounded-lg bg-[var(--bg-input)] border border-[var(--border-color)] text-[var(--text-primary)] text-xs"
            />
          </label>
          {(startDate || endDate) && (
            <button
              type="button"
              onClick={() => onChangeDates('', '')}
              className="px-3 py-1.5 rounded-lg bg-slate-500/10 hover:bg-slate-500/20 text-xs text-[var(--text-primary)]"
            >
              Reset Dates
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard title="Total Store Visits" value={stats.total_visits} icon={Users} color="indigo" />
        <StatCard
          title="Returning Customers"
          value={stats.returning_customers}
          change={`${Math.round((stats.returning_customers / (stats.total_visits || 1)) * 100)}% of logged visits`}
          icon={UserCheck}
          color="emerald"
        />
        <StatCard title="Unknown Visitors" value={stats.unknown_customers} icon={UserX} color="amber" />
        <StatCard
          title="Positive Customer Reviews"
          value={stats.positive_reviews}
          change={`${stats.negative_reviews} Negative logged`}
          icon={Smile}
          color="sky"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 p-6 rounded-2xl glass-panel">
          <h3 className="text-base font-bold text-[var(--text-primary)] mb-4">Daily Customer Traffic Trend</h3>
          <div className="h-72">
            <Line data={lineChartData} options={chartOptions} />
          </div>
        </div>

        <div className="p-6 rounded-2xl glass-panel flex flex-col justify-between">
          <h3 className="text-base font-bold text-[var(--text-primary)] mb-4">Sentiment Distribution</h3>
          <div className="h-60 relative flex items-center justify-center">
            <Doughnut
              data={doughnutChartData}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'bottom', labels: { color: chartTextColor } } },
              }}
            />
          </div>
          <div className="mt-4 pt-4 border-t border-[var(--border-color)] flex justify-around text-center text-xs">
            <div>
              <span className="text-emerald-400 font-bold block text-base">{stats.positive_reviews}</span>
              <span className="text-[var(--text-secondary)]">Positive</span>
            </div>
            <div>
              <span className="text-blue-400 font-bold block text-base">{stats.neutral_reviews}</span>
              <span className="text-[var(--text-secondary)]">Neutral</span>
            </div>
            <div>
              <span className="text-rose-400 font-bold block text-base">{stats.negative_reviews}</span>
              <span className="text-[var(--text-secondary)]">Negative</span>
            </div>
          </div>
        </div>
      </div>

      <div className="p-6 rounded-2xl glass-panel">
        <h3 className="text-base font-bold text-[var(--text-primary)] mb-4">Product Category Distribution (CV Model)</h3>
        <div className="h-64">
          <Bar data={barChartData} options={chartOptions} />
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
