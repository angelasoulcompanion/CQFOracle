import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Layout } from './components/layout';
import { Dashboard, Portfolios, PortfolioDetail, Assets, MPTAnalysis, WatchList, Market } from './pages';

// Create a query client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

// Placeholder pages for modules not yet implemented
const PlaceholderPage = ({ title }: { title: string }) => (
  <div className="flex items-center justify-center h-64">
    <div className="text-center">
      <h2 className="text-2xl font-bold text-white mb-2">{title}</h2>
      <p className="text-slate-400">Coming soon...</p>
    </div>
  </div>
);

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="portfolios" element={<Portfolios />} />
            <Route path="portfolios/:id" element={<PortfolioDetail />} />
            <Route path="assets" element={<Assets />} />
            <Route path="mpt" element={<MPTAnalysis />} />
            <Route path="market" element={<Market />} />
            <Route path="watchlist" element={<WatchList />} />
            <Route path="metrics" element={<PlaceholderPage title="Performance Metrics" />} />
            <Route path="risk" element={<PlaceholderPage title="Risk Analysis" />} />
            <Route path="options" element={<PlaceholderPage title="Options Pricing" />} />
            <Route path="fixed-income" element={<PlaceholderPage title="Fixed Income" />} />
            <Route path="monte-carlo" element={<PlaceholderPage title="Monte Carlo Simulation" />} />
            <Route path="settings" element={<PlaceholderPage title="Settings" />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
