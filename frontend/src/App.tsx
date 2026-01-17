import { useState, useEffect } from 'react';
import { Layout } from '@/components/Layout';
import { QuoteRequestsPage } from '@/pages/QuoteRequestsPage';
import { QuotesPage } from '@/pages/QuotesPage';
import { RateSheetsPage } from '@/pages/RateSheetsPage';
import { SOPsPage } from '@/pages/SOPsPage';
import { LoginPage } from '@/pages/LoginPage';
import { checkAuth, logout } from '@/lib/api';
import { Loader2 } from 'lucide-react';

export type PageType = 'requests' | 'quotes' | 'rate-sheets' | 'sops';

function App() {
  const [currentPage, setCurrentPage] = useState<PageType>('requests');
  const [isAuthenticated, setIsAuthenticated] = useState<boolean | null>(null);

  useEffect(() => {
    checkAuth().then(setIsAuthenticated);
  }, []);

  const handleLogin = () => {
    setIsAuthenticated(true);
  };

  const handleLogout = async () => {
    await logout();
    setIsAuthenticated(false);
  };

  // Loading state
  if (isAuthenticated === null) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  // Not authenticated - show login
  if (!isAuthenticated) {
    return <LoginPage onLogin={handleLogin} />;
  }

  const renderPage = () => {
    switch (currentPage) {
      case 'requests':
        return <QuoteRequestsPage />;
      case 'quotes':
        return <QuotesPage />;
      case 'rate-sheets':
        return <RateSheetsPage />;
      case 'sops':
        return <SOPsPage />;
    }
  };

  return (
    <Layout currentPage={currentPage} onNavigate={setCurrentPage} onLogout={handleLogout}>
      {renderPage()}
    </Layout>
  );
}

export default App;
