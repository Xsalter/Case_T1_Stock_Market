import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MantineProvider } from '@mantine/core';
import { Notifications } from '@mantine/notifications';
import { NavigationProgress } from '@mantine/nprogress';

// Стили Mantine
import '@mantine/core/styles.css';
import '@mantine/notifications/styles.css';
import '@mantine/dates/styles.css';
import '@mantine/nprogress/styles.css';
import './index.css'; 

import App from './App';
import { ErrorBoundary } from './components/ErrorBoundary';

// Настройка React Query
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1, // Не спамим запросами, если бэкенд лежит
      refetchOnWindowFocus: false, // Не дергаем сервер при переключении вкладок
    },
  },
});

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <MantineProvider defaultColorScheme="light">
        {/* Полоса загрузки сверху страницы */}
        <NavigationProgress />
        
        {/* Всплывающие уведомления */}
        <Notifications position="top-right" />
        
        <BrowserRouter>
          <ErrorBoundary>
            <App />
          </ErrorBoundary>
        </BrowserRouter>
      </MantineProvider>
    </QueryClientProvider>
  </React.StrictMode>
);