import React, { useEffect, useRef, useState } from 'react';
import { useIsFetching, useIsMutating } from '@tanstack/react-query';
import type { TabId } from '../types/api';

interface TopProgressBarProps {
  activeTab: TabId;
}

const TopProgressBar: React.FC<TopProgressBarProps> = ({ activeTab }) => {
  const isFetching = useIsFetching();
  const isMutating = useIsMutating();
  const networkActive = isFetching + isMutating > 0;

  const [progress, setProgress] = useState(0);
  const [visible, setVisible] = useState(false);
  const prevTabRef = useRef<TabId>(activeTab);

  // Trigger brief progress sweep on tab navigation or active network calls
  useEffect(() => {
    const tabChanged = prevTabRef.current !== activeTab;
    prevTabRef.current = activeTab;

    if (!networkActive && !tabChanged) return;

    setVisible(true);
    setProgress((p) => (p > 15 && p < 85 ? p : 24));

    const midTimer = window.setTimeout(() => {
      setProgress((p) => Math.max(p, networkActive ? 78 : 92));
    }, 90);

    if (!networkActive) {
      const doneTimer = window.setTimeout(() => {
        setProgress(100);
      }, 210);
      const hideTimer = window.setTimeout(() => {
        setVisible(false);
        setProgress(0);
      }, 450);
      return () => {
        window.clearTimeout(midTimer);
        window.clearTimeout(doneTimer);
        window.clearTimeout(hideTimer);
      };
    }

    return () => {
      window.clearTimeout(midTimer);
    };
  }, [activeTab, networkActive]);

  // Finish bar when network requests settle
  useEffect(() => {
    if (networkActive || !visible) return;
    setProgress(100);
    const hideTimer = window.setTimeout(() => {
      setVisible(false);
      setProgress(0);
    }, 260);
    return () => window.clearTimeout(hideTimer);
  }, [networkActive, visible]);

  return (
    <div
      aria-hidden="true"
      className={`fixed top-0 left-0 right-0 z-50 h-[2.5px] pointer-events-none transition-opacity duration-200 ${
        visible ? 'opacity-100' : 'opacity-0'
      }`}
    >
      <div
        className="h-full prism-progress-bar transition-[width] duration-200 ease-out"
        style={{ width: `${progress}%` }}
      />
    </div>
  );
};

export default TopProgressBar;
