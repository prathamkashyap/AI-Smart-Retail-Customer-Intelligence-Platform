import { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import GuidedDemoPanel from './components/GuidedDemoPanel';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import TopProgressBar from './components/TopProgressBar';
import { useUrlState } from './hooks/useUrlState';
import ChatbotPage from './pages/ChatbotPage';
import CustomerRecognition from './pages/CustomerRecognition';
import Dashboard from './pages/Dashboard';
import ProductClassification from './pages/ProductClassification';
import RetailIntelligencePage from './pages/RetailIntelligencePage';
import SentimentAnalysis from './pages/SentimentAnalysis';
import StatisticsPage from './pages/StatisticsPage';
import { api } from './services/api';
import type { TabId } from './types/api';

const THEME_STORAGE_KEY = 'smart_retail_theme';

function getInitialDarkMode(): boolean {
  try {
    return localStorage.getItem(THEME_STORAGE_KEY) !== 'light';
  } catch {
    return true;
  }
}

const HEADER_META: Record<TabId, { title: string; subtitle: string }> = {
  dashboard: {
    title: 'Store Intelligence Overview',
    subtitle: 'Retail demos and operator analytics.',
  },
  retail: {
    title: 'Retail Intelligence (UCI Online Retail II)',
    subtitle: 'Operator-only UK online/wholesale analytics, RFM, Apriori, and weekly demand forecasts.',
  },
  face: {
    title: 'Customer Intelligence',
    subtitle: 'Biometrics are disabled; operator-verified customer codes are supported by the API.',
  },
  product: {
    title: 'Visual Product Search',
    subtitle: 'Genuine-model results are shown only when verified catalog artifacts are available.',
  },
  sentiment: {
    title: 'Customer Review Sentiment Analysis',
    subtitle: 'Negation-preserving TF-IDF + Logistic Regression classification (Positive, Negative, Neutral).',
  },
  chatbot: {
    title: 'Smart Customer Support Chatbot',
    subtitle: 'BM25 knowledge-base retrieval with citations and explicit abstention.',
  },
  stats: {
    title: 'System Analytics & Logs',
    subtitle: 'Stored predictions from authorized requests.',
  },
};

export function App() {
  const { state, updateUrlState } = useUrlState();
  const [darkMode, setDarkMode] = useState<boolean>(getInitialDarkMode);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const healthQuery = useQuery({
    queryKey: ['health'],
    queryFn: api.getHealth,
    retry: false,
    staleTime: 60_000,
  });

  useEffect(() => {
    document.documentElement.classList.toggle('light', !darkMode);
    try {
      localStorage.setItem(THEME_STORAGE_KEY, darkMode ? 'dark' : 'light');
    } catch {
      // Ignore storage errors in restricted contexts
    }
  }, [darkMode]);

  const headerMeta = HEADER_META[state.tab];

  const renderPage = () => {
    switch (state.tab) {
      case 'dashboard':
        return (
          <Dashboard
            startDate={state.startDate}
            endDate={state.endDate}
            onChangeDates={(startDate, endDate) => updateUrlState({ startDate, endDate })}
            onSelectTab={(tab) => updateUrlState({ tab })}
            health={healthQuery.data}
          />
        );
      case 'retail':
        return <RetailIntelligencePage />;
      case 'face':
        return <CustomerRecognition />;
      case 'product':
        return <ProductClassification health={healthQuery.data} />;
      case 'sentiment':
        return <SentimentAnalysis health={healthQuery.data} />;
      case 'chatbot':
        return <ChatbotPage health={healthQuery.data} />;
      case 'stats':
        return <StatisticsPage />;
    }
  };

  return (
    <div className="flex min-h-screen bg-[var(--bg-primary)] text-[var(--text-primary)] font-sans antialiased transition-colors duration-300">
      <TopProgressBar activeTab={state.tab} />
      <Sidebar
        activeTab={state.tab}
        onSelectTab={(tab) => updateUrlState({ tab })}
        collapsed={state.sidebarCollapsed}
        onToggleCollapse={() => updateUrlState({ sidebarCollapsed: !state.sidebarCollapsed })}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <Header
          title={headerMeta.title}
          subtitle={headerMeta.subtitle}
          darkMode={darkMode}
          onToggleTheme={() => setDarkMode((d) => !d)}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
          guidedDemoOpen={state.guidedDemoOpen}
          onToggleGuidedDemo={() => updateUrlState({ guidedDemoOpen: !state.guidedDemoOpen })}
          health={healthQuery.data}
          healthLoading={healthQuery.isLoading}
          healthError={healthQuery.isError}
        />

        {state.guidedDemoOpen && (
          <GuidedDemoPanel
            onSelectTab={(tab) => updateUrlState({ tab })}
            onClose={() => updateUrlState({ guidedDemoOpen: false })}
          />
        )}

        <main className="flex-1 overflow-y-auto pb-12">{renderPage()}</main>
      </div>
    </div>
  );
}

export default App;
