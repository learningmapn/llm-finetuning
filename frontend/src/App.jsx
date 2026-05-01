import { Route, Routes, useLocation } from 'react-router-dom';
import Sidebar from './components/Sidebar.jsx';
import Topbar from './components/Topbar.jsx';
import TokenGate from './components/TokenGate.jsx';
import DashboardPage from './pages/DashboardPage.jsx';
import DatasetsPage from './pages/DatasetsPage.jsx';
import DatasetDetailPage from './pages/DatasetDetailPage.jsx';
import TrainingPage from './pages/TrainingPage.jsx';
import TrainingDetailPage from './pages/TrainingDetailPage.jsx';
import ModelsPage from './pages/ModelsPage.jsx';
import PlaygroundPage from './pages/PlaygroundPage.jsx';
import HelpPage from './pages/HelpPage.jsx';
import { useI18n } from './contexts/LanguageContext.jsx';

function getTitleKey(pathname) {
  if (pathname === '/') return ['page.dashboard.title', 'page.dashboard.subtitle'];
  if (pathname.startsWith('/datasets/')) return ['page.datasetDetail.title', ''];
  if (pathname === '/datasets') return ['page.datasets.title', 'page.datasets.subtitle'];
  if (pathname.startsWith('/training/')) return ['page.trainingDetail.title', ''];
  if (pathname === '/training') return ['page.training.title', 'page.training.subtitle'];
  if (pathname === '/models') return ['page.models.title', 'page.models.subtitle'];
  if (pathname === '/playground') return ['page.playground.title', 'page.playground.subtitle'];
  if (pathname === '/help') return ['page.help.title', 'page.help.subtitle'];
  return ['app.brandFull', ''];
}

export default function App() {
  const loc = useLocation();
  const { t } = useI18n();
  const [titleKey, subKey] = getTitleKey(loc.pathname);

  return (
    <TokenGate>
      <div className="flex h-screen overflow-hidden">
        <Sidebar />
        <div className="flex flex-1 flex-col overflow-hidden">
          <Topbar title={t(titleKey)} subtitle={subKey ? t(subKey) : ''} />
          <main className="flex-1 overflow-y-auto px-6 py-6">
            <Routes>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/datasets" element={<DatasetsPage />} />
              <Route path="/datasets/:id" element={<DatasetDetailPage />} />
              <Route path="/training" element={<TrainingPage />} />
              <Route path="/training/:id" element={<TrainingDetailPage />} />
              <Route path="/models" element={<ModelsPage />} />
              <Route path="/playground" element={<PlaygroundPage />} />
              <Route path="/help" element={<HelpPage />} />
            </Routes>
          </main>
        </div>
      </div>
    </TokenGate>
  );
}
