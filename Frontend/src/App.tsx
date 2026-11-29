import { Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from './components/Layout';
import { NewRunPage } from './pages/NewRunPage';
import { RunDetailsPage } from './pages/RunDetailsPage';
import { HistoryPage } from './pages/HistoryPage';
import { TablesPage } from './pages/TablesPage';
import { NotFoundPage } from './pages/NotFoundPage';

export default function App() {
  return (
    <Routes>
      {/* Основной Layout с шапкой и навигацией */}
      <Route path="/" element={<Layout />}>
        
        {/* При заходе на корень - редирект на создание проверки */}
        <Route index element={<Navigate to="/new" replace />} />
        
        {/* Основные страницы */}
        <Route path="new" element={<NewRunPage />} />
        <Route path="runs" element={<HistoryPage />} />
        <Route path="runs/:runId" element={<RunDetailsPage />} />
        <Route path="tables" element={<TablesPage />} />
        
        {/* Страница 404 для любых несуществующих путей */}
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}