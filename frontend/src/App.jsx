import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import Dashboard from './pages/Dashboard';
import CustomerRecognition from './pages/CustomerRecognition';
import ProductClassification from './pages/ProductClassification';
import SentimentAnalysis from './pages/SentimentAnalysis';
import ChatbotPage from './pages/ChatbotPage';
import StatisticsPage from './pages/StatisticsPage';

function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [darkMode, setDarkMode] = useState(true);

  // Sync state to DOM root element
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.remove('light');
    } else {
      document.documentElement.classList.add('light');
    }
  }, [darkMode]);

  const getHeaderMeta = () => {
    switch (activeTab) {
      case 'dashboard':
        return {
          title: 'Store Intelligence Overview',
          subtitle: 'Retail demos and operator analytics.',
        };
      case 'face':
        return {
          title: 'Customer Intelligence',
          subtitle: 'Biometrics are disabled; operator-verified customer codes are supported by the API.',
        };
      case 'product':
        return {
          title: 'Visual Product Search',
          subtitle: 'Genuine-model results are shown only when verified catalog artifacts are available.',
        };
      case 'sentiment':
        return {
          title: 'Customer Review Sentiment Analysis',
          subtitle: 'TF-IDF + Logistic Regression NLP classification (Positive, Negative, Neutral).',
        };
      case 'chatbot':
        return {
          title: 'Smart Customer Support Chatbot',
          subtitle: 'Hybrid FAQ rule engine with ML Intent Classification fallback.',
        };
      case 'stats':
        return {
          title: 'System Analytics & Logs',
          subtitle: 'Stored predictions from authorized requests.',
        };
      default:
        return { title: 'Smart Retail AI Platform', subtitle: 'AI-Powered Customer Intelligence' };
    }
  };

  const renderPage = () => {
    switch (activeTab) {
      case 'dashboard':
        return <Dashboard />;
      case 'face':
        return <CustomerRecognition />;
      case 'product':
        return <ProductClassification />;
      case 'sentiment':
        return <SentimentAnalysis />;
      case 'chatbot':
        return <ChatbotPage />;
      case 'stats':
        return <StatisticsPage />;
      default:
        return <Dashboard />;
    }
  };

  const headerMeta = getHeaderMeta();

  return (
    <div className="flex min-h-screen bg-[var(--bg-primary)] text-[var(--text-primary)] font-sans antialiased transition-colors duration-300">
      {/* Sidebar Navigation */}
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Header
          title={headerMeta.title}
          subtitle={headerMeta.subtitle}
          darkMode={darkMode}
          setDarkMode={setDarkMode}
        />
        <main className="flex-1 overflow-y-auto pb-12">{renderPage()}</main>
      </div>
    </div>
  );
}

export default App;
