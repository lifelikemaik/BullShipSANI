import { Ship, FileText, Send, FileSpreadsheet, ClipboardList, LogOut } from 'lucide-react';
import { Button } from '@/components/ui/button';
import type { PageType } from '@/App';

interface LayoutProps {
  children: React.ReactNode;
  currentPage: PageType;
  onNavigate: (page: PageType) => void;
  onLogout?: () => void;
}

export function Layout({ children, currentPage, onNavigate, onLogout }: LayoutProps) {
  return (
    <div className="min-h-screen bg-background">
      <header className="border-b">
        <div className="container mx-auto flex h-16 items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <Ship className="h-6 w-6" />
            <span className="text-xl font-bold">BullShip</span>
          </div>
          <nav className="flex items-center gap-2">
            <Button
              variant={currentPage === 'requests' ? 'default' : 'ghost'}
              onClick={() => onNavigate('requests')}
            >
              <FileText className="mr-2 h-4 w-4" />
              Quote Requests
            </Button>
            <Button
              variant={currentPage === 'quotes' ? 'default' : 'ghost'}
              onClick={() => onNavigate('quotes')}
            >
              <Send className="mr-2 h-4 w-4" />
              Sent Quotes
            </Button>
            <Button
              variant={currentPage === 'rate-sheets' ? 'default' : 'ghost'}
              onClick={() => onNavigate('rate-sheets')}
            >
              <FileSpreadsheet className="mr-2 h-4 w-4" />
              Rate Sheets
            </Button>
            <Button
              variant={currentPage === 'sops' ? 'default' : 'ghost'}
              onClick={() => onNavigate('sops')}
            >
              <ClipboardList className="mr-2 h-4 w-4" />
              SOPs
            </Button>
            {onLogout && (
              <>
                <div className="w-px h-6 bg-border mx-2" />
                <Button variant="ghost" size="icon" onClick={onLogout} title="Logout">
                  <LogOut className="h-4 w-4" />
                </Button>
              </>
            )}
          </nav>
        </div>
      </header>
      <main className="container mx-auto px-4 py-8">{children}</main>
    </div>
  );
}
