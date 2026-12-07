import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppStateProvider } from './context/AppStateContext';
import { Layout } from './components/Layout';
import { LandingPage } from './pages/LandingPage';
import { DashboardPage } from './pages/DashboardPage';
import { CitizenProfilePage } from './pages/CitizenProfilePage';
import { SchemeDiscoveryPage } from './pages/SchemeDiscoveryPage';
import { EligibilityResultsPage } from './pages/EligibilityResultsPage';
import { EvidenceExplorerPage } from './pages/EvidenceExplorerPage';
import { DocumentReadinessPage } from './pages/DocumentReadinessPage';
import { ApplicationGuidePage } from './pages/ApplicationGuidePage';
import { MyCasesPage } from './pages/MyCasesPage';

export function App() {
  return (
    <AppStateProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route element={<Layout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/profile" element={<CitizenProfilePage />} />
            <Route path="/schemes" element={<SchemeDiscoveryPage />} />
            <Route path="/results" element={<EligibilityResultsPage />} />
            <Route path="/evidence" element={<EvidenceExplorerPage />} />
            <Route path="/documents" element={<DocumentReadinessPage />} />
            <Route path="/guide" element={<ApplicationGuidePage />} />
            <Route path="/cases" element={<MyCasesPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AppStateProvider>
  );
}

export default App;
