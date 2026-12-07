import { useCallback, useEffect, useState } from 'react';
import type { TabId } from '../types/api';

const VALID_TABS: readonly TabId[] = ['dashboard', 'retail', 'face', 'product', 'sentiment', 'chatbot', 'stats'];

export interface UrlViewState {
  tab: TabId;
  startDate: string;
  endDate: string;
  sidebarCollapsed: boolean;
  guidedDemoOpen: boolean;
}

function parseUrlState(): UrlViewState {
  const params = new URLSearchParams(window.location.search);
  const rawTab = params.get('tab') as TabId | null;
  const tab: TabId = rawTab && VALID_TABS.includes(rawTab) ? rawTab : 'dashboard';
  return {
    tab,
    startDate: params.get('start') || '',
    endDate: params.get('end') || '',
    sidebarCollapsed: params.get('sidebar') === 'collapsed',
    guidedDemoOpen: params.get('demo') === '1',
  };
}

export function useUrlState() {
  const [state, setState] = useState<UrlViewState>(() => parseUrlState());

  useEffect(() => {
    const onPopState = () => setState(parseUrlState());
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  const updateUrlState = useCallback((patch: Partial<UrlViewState>) => {
    setState((prev) => {
      const next = { ...prev, ...patch };
      const params = new URLSearchParams();
      if (next.tab !== 'dashboard') params.set('tab', next.tab);
      if (next.startDate) params.set('start', next.startDate);
      if (next.endDate) params.set('end', next.endDate);
      if (next.sidebarCollapsed) params.set('sidebar', 'collapsed');
      if (next.guidedDemoOpen) params.set('demo', '1');
      const qs = params.toString();
      const target = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
      window.history.replaceState(null, '', target);
      return next;
    });
  }, []);

  return { state, updateUrlState };
}
