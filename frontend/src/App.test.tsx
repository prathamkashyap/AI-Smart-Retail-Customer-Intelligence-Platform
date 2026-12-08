import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import axios from 'axios';
import App from './App';
import { api } from './services/api';

vi.mock('react-chartjs-2', () => ({
  Line: () => <div data-testid="line-chart" />,
  Doughnut: () => <div data-testid="doughnut-chart" />,
  Bar: () => <div data-testid="bar-chart" />,
}));

function renderApp(initialUrl = '/') {
  window.history.replaceState(null, '', initialUrl);
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  );
}

function make401() {
  return new axios.AxiosError('Unauthorized', 'ERR_BAD_REQUEST', undefined, undefined, {
    status: 401,
    statusText: 'Unauthorized',
    headers: {},
    config: {} as never,
    data: { message: 'Operator authentication is required.' },
  });
}

describe('SmartRetail M5 Frontend', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
    document.documentElement.classList.remove('light');
    vi.spyOn(api, 'getHealth').mockResolvedValue({
      status: 'ok',
      components: { product_vision: true, sentiment_model: true, chatbot_faq: true },
    });
    vi.spyOn(api, 'getDashboardStats').mockRejectedValue(make401());
    vi.spyOn(api, 'getRetailSummary').mockRejectedValue(make401());
  });

  it('shows anonymous isolation on dashboard and live model availability pills', async () => {
    renderApp('/');
    expect(await screen.findByText(/Stored analytics require operator access/i)).toBeInTheDocument();
    expect(await screen.findByText(/product vision: ready/i)).toBeInTheDocument();
    expect(screen.getByText(/sentiment model: ready/i)).toBeInTheDocument();
  });

  it('persists theme choice across renders in localStorage', async () => {
    renderApp('/');
    const toggleBtn = screen.getByRole('button', { name: /Switch to Light Mode/i });
    fireEvent.click(toggleBtn);
    expect(document.documentElement.classList.contains('light')).toBe(true);
    expect(localStorage.getItem('smart_retail_theme')).toBe('light');
  });

  it('collapses sidebar and syncs tab & sidebar state to URL query params', async () => {
    renderApp('/');
    fireEvent.click(screen.getByRole('button', { name: /Collapse sidebar/i }));
    expect(window.location.search).toContain('sidebar=collapsed');

    fireEvent.click(screen.getByRole('button', { name: /Expand sidebar/i }));
    expect(window.location.search).not.toContain('sidebar=collapsed');

    fireEvent.click(screen.getByRole('button', { name: 'Sentiment Analysis' }));
    expect(window.location.search).toContain('tab=sentiment');
  });

  it('opens Guided Demo and runs credential-free sample sentiment prompt', async () => {
    const sentimentSpy = vi.spyOn(api, 'analyzeSentiment').mockResolvedValue({
      text: 'The product is not good at all, packaging arrived damaged.',
      sentiment: 'Negative',
      confidence: 0.91,
      clean_tokens: ['product', 'not', 'good', 'packaging', 'damaged'],
      aspects: [{ aspect: 'packaging', aspect_sentiment: 'Negative' }],
    });

    renderApp('/?tab=sentiment');
    fireEvent.click(screen.getByRole('button', { name: /Guided Demo/i }));
    expect(screen.getByLabelText('Guided platform walkthrough')).toBeInTheDocument();

    fireEvent.click(await screen.findByRole('button', { name: /The product is not good at all/i }));
    await waitFor(() => expect(sentimentSpy).toHaveBeenCalledTimes(1));
    expect(await screen.findByText('Negative')).toBeInTheDocument();
    expect(screen.getByText(/packaging: Negative/i)).toBeInTheDocument();
  });

  it('keeps Retail Intelligence operator-gated on 401 without fabricated stats', async () => {
    renderApp('/?tab=retail');
    expect(await screen.findByText(/Operator Access Required/i)).toBeInTheDocument();
    expect(screen.getByText(/UK online retailer, wholesale-heavy/i)).toBeInTheDocument();
  });

  it('stores operator API key in sessionStorage only via Operator Sign-In modal', async () => {
    sessionStorage.clear();
    renderApp('/');
    fireEvent.click(await screen.findByRole('button', { name: /Operator Sign-In/i }));
    const input = screen.getByLabelText(/X-API-Key/i);
    fireEvent.change(input, { target: { value: 'test-operator-key-1234567890abcdef' } });
    fireEvent.click(screen.getByRole('button', { name: /Unlock Operator Views/i }));

    expect(sessionStorage.getItem('smart_retail_operator_key')).toBe('test-operator-key-1234567890abcdef');
    expect(localStorage.getItem('smart_retail_operator_key')).toBeNull();
    expect(await screen.findByRole('button', { name: /Operator Active/i })).toBeInTheDocument();
  });
});
