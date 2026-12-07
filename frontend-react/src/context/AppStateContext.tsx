import React, { createContext, useContext, useEffect, useState } from 'react';
import type { CitizenProfileInput, NavigatorResponse, SchemeDetail } from '../types/api';

interface AppStateContextValue {
  activeResult: NavigatorResponse | null;
  setActiveResult: (res: NavigatorResponse | null) => void;
  activeProfile: CitizenProfileInput | null;
  setActiveProfile: (profile: CitizenProfileInput | null) => void;
  activeDescription: string;
  setActiveDescription: (desc: string) => void;
  activeCaseId: string | null;
  setActiveCaseId: (id: string | null) => void;
  checkedDocuments: Record<string, boolean>;
  toggleDocument: (docName: string) => void;
  setCheckedDocumentsMap: (docs: Record<string, boolean>) => void;
  recentlyViewedSchemes: SchemeDetail[];
  recordViewedScheme: (scheme: SchemeDetail) => void;
}

const AppStateContext = createContext<AppStateContextValue | undefined>(undefined);

const RECENT_SCHEMES_KEY = 'jansahayak_recent_schemes';
const CHECKED_DOCS_KEY = 'jansahayak_checked_docs';

export function AppStateProvider({ children }: { children: React.ReactNode }) {
  const [activeResult, setActiveResult] = useState<NavigatorResponse | null>(null);
  const [activeProfile, setActiveProfile] = useState<CitizenProfileInput | null>(null);
  const [activeDescription, setActiveDescription] = useState<string>('');
  const [activeCaseId, setActiveCaseId] = useState<string | null>(null);

  const [checkedDocuments, setCheckedDocuments] = useState<Record<string, boolean>>(() => {
    try {
      const raw = localStorage.getItem(CHECKED_DOCS_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch {
      return {};
    }
  });

  const [recentlyViewedSchemes, setRecentlyViewedSchemes] = useState<SchemeDetail[]>(() => {
    try {
      const raw = localStorage.getItem(RECENT_SCHEMES_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(CHECKED_DOCS_KEY, JSON.stringify(checkedDocuments));
    } catch {
      // ignore storage quota errors
    }
  }, [checkedDocuments]);

  const toggleDocument = (docName: string) => {
    setCheckedDocuments((prev) => ({
      ...prev,
      [docName]: !prev[docName],
    }));
  };

  const setCheckedDocumentsMap = (docs: Record<string, boolean>) => {
    setCheckedDocuments(docs);
  };

  const recordViewedScheme = (scheme: SchemeDetail) => {
    setRecentlyViewedSchemes((prev) => {
      const filtered = prev.filter((s) => s.id !== scheme.id);
      const updated = [scheme, ...filtered].slice(0, 5);
      try {
        localStorage.setItem(RECENT_SCHEMES_KEY, JSON.stringify(updated));
      } catch {
        // ignore
      }
      return updated;
    });
  };

  return (
    <AppStateContext.Provider
      value={{
        activeResult,
        setActiveResult,
        activeProfile,
        setActiveProfile,
        activeDescription,
        setActiveDescription,
        activeCaseId,
        setActiveCaseId,
        checkedDocuments,
        toggleDocument,
        setCheckedDocumentsMap,
        recentlyViewedSchemes,
        recordViewedScheme,
      }}
    >
      {children}
    </AppStateContext.Provider>
  );
}

export function useAppState() {
  const ctx = useContext(AppStateContext);
  if (!ctx) throw new Error('useAppState must be used within AppStateProvider');
  return ctx;
}
