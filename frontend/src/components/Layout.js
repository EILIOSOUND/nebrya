import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import {
  LayoutDashboard,
  Film,
  Plus,
  Settings,
  History,
  LogOut,
  Menu,
  X,
  Zap,
  ChevronRight,
  User,
} from 'lucide-react';
import { Button } from './ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from './ui/dropdown-menu';
import { cn } from '../lib/utils';

const navItems = [
  { path: '/', label: 'Tableau de bord', icon: LayoutDashboard },
  { path: '/episodes', label: 'Épisodes', icon: Film },
  { path: '/create', label: 'Créer un épisode', icon: Plus },
  { path: '/history', label: 'Historique', icon: History },
  { path: '/settings', label: 'Paramètres', icon: Settings },
];

const Layout = ({ children }) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-nebrya-bg flex">
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed lg:static inset-y-0 left-0 z-50 w-72 bg-nebrya-bg-secondary border-r border-nebrya-border',
          'transform transition-transform duration-300 ease-in-out lg:transform-none',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="p-6 border-b border-nebrya-border">
            <Link to="/" className="flex items-center gap-3 group">
              <div className="w-10 h-10 rounded-xl bg-nebrya-primary/20 flex items-center justify-center group-hover:bg-nebrya-primary/30 transition-colors">
                <Zap className="w-6 h-6 text-nebrya-primary" />
              </div>
              <div>
                <h1 className="text-lg font-heading font-black text-white">
                  Nébrya
                </h1>
                <p className="text-xs text-nebrya-text-muted">
                  Production Studio
                </p>
              </div>
            </Link>
          </div>

          {/* Navigation */}
          <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
            {navItems.map((item) => {
              const isActive = location.pathname === item.path;
              const Icon = item.icon;

              return (
                <Link
                  key={item.path}
                  to={item.path}
                  data-testid={`nav-${item.path.replace('/', '') || 'dashboard'}`}
                  onClick={() => setSidebarOpen(false)}
                  className={cn(
                    'sidebar-link',
                    isActive && 'active'
                  )}
                >
                  <Icon className="w-5 h-5" />
                  <span className="flex-1">{item.label}</span>
                  {isActive && (
                    <ChevronRight className="w-4 h-4 text-nebrya-primary" />
                  )}
                </Link>
              );
            })}
          </nav>

          {/* User section */}
          <div className="p-4 border-t border-nebrya-border">
            <div className="flex items-center gap-3 px-4 py-3 rounded-lg bg-nebrya-bg-tertiary">
              <div className="w-10 h-10 rounded-full bg-nebrya-primary/20 flex items-center justify-center">
                <User className="w-5 h-5 text-nebrya-primary" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-white truncate">
                  {user?.name}
                </p>
                <p className="text-xs text-nebrya-text-muted truncate">
                  {user?.email}
                </p>
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col min-h-screen">
        {/* Top header */}
        <header className="sticky top-0 z-30 glass">
          <div className="flex items-center justify-between h-16 px-4 lg:px-8">
            {/* Mobile menu button */}
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="lg:hidden p-2 rounded-lg hover:bg-nebrya-border text-nebrya-text-secondary hover:text-white transition-colors"
              data-testid="mobile-menu-btn"
            >
              {sidebarOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>

            {/* Page title - shows current page */}
            <div className="hidden lg:block">
              <h2 className="text-lg font-heading font-bold text-white">
                {navItems.find((item) => item.path === location.pathname)?.label || 'Dossiers Nébrya'}
              </h2>
            </div>

            {/* Mobile logo */}
            <div className="lg:hidden flex items-center gap-2">
              <Zap className="w-5 h-5 text-nebrya-primary" />
              <span className="font-heading font-bold text-white">Nébrya</span>
            </div>

            {/* Actions */}
            <div className="flex items-center gap-3">
              <Link to="/create">
                <Button
                  data-testid="header-create-btn"
                  className="btn-primary hidden sm:flex items-center gap-2"
                >
                  <Plus className="w-4 h-4" />
                  <span>Créer</span>
                </Button>
              </Link>

              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <button
                    className="w-10 h-10 rounded-full bg-nebrya-bg-tertiary border border-nebrya-border flex items-center justify-center hover:border-nebrya-primary/50 transition-colors"
                    data-testid="user-menu-btn"
                  >
                    <User className="w-5 h-5 text-nebrya-text-secondary" />
                  </button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-56 bg-nebrya-bg-secondary border-nebrya-border">
                  <div className="px-3 py-2">
                    <p className="text-sm font-medium text-white">{user?.name}</p>
                    <p className="text-xs text-nebrya-text-muted">{user?.email}</p>
                  </div>
                  <DropdownMenuSeparator className="bg-nebrya-border" />
                  <DropdownMenuItem asChild>
                    <Link to="/settings" className="cursor-pointer text-nebrya-text-secondary hover:text-white">
                      <Settings className="w-4 h-4 mr-2" />
                      Paramètres
                    </Link>
                  </DropdownMenuItem>
                  <DropdownMenuSeparator className="bg-nebrya-border" />
                  <DropdownMenuItem
                    onClick={handleLogout}
                    className="cursor-pointer text-nebrya-error hover:text-nebrya-error focus:text-nebrya-error"
                    data-testid="logout-btn"
                  >
                    <LogOut className="w-4 h-4 mr-2" />
                    Déconnexion
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 p-4 lg:p-8">
          <div className="page-enter">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
};

export default Layout;
