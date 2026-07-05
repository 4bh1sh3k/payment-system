import React from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { 
  LayoutDashboard, 
  History, 
  User, 
  ShieldCheck, 
  LogOut, 
  Wallet,
  Menu,
  X
} from 'lucide-react';

const Layout = ({ children }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const menuItems = [
    { name: 'Dashboard', path: '/', icon: LayoutDashboard, roles: ['user', 'admin'] },
    { name: 'Transactions', path: '/transactions', icon: History, roles: ['user', 'admin'] },
    { name: 'Admin Controls', path: '/admin', icon: ShieldCheck, roles: ['admin'] },
  ];

  const activeClass = 'bg-blue-600/20 text-blue-400 border-l-4 border-blue-500';
  const inactiveClass = 'text-gray-400 hover:bg-gray-800/40 hover:text-gray-200 border-l-4 border-transparent';

  const visibleMenuItems = menuItems.filter(item => item.roles.includes(user?.role));

  return (
    <div className="flex min-h-screen bg-[#070a13] text-gray-200">
      {/* Sidebar - Desktop */}
      <aside className="hidden md:flex flex-col w-64 glass-panel border-r border-gray-800/40">
        {/* Branding header */}
        <div className="flex items-center gap-3 px-6 py-6 border-b border-gray-800/40">
          <div className="p-2.5 bg-blue-600/10 rounded-xl border border-blue-500/20">
            <Wallet className="w-6 h-6 text-blue-500" />
          </div>
          <div>
            <h1 className="font-display font-bold text-sm tracking-wide text-white leading-tight">EPP PLATFORM</h1>
            <span className="text-[10px] text-gray-500 font-medium uppercase tracking-widest">Enterprise Ledger</span>
          </div>
        </div>

        {/* Navigation links */}
        <nav className="flex-1 px-4 py-6 space-y-1">
          {visibleMenuItems.map((item) => {
            const isActive = location.pathname === item.path;
            const Icon = item.icon;
            return (
              <Link
                key={item.name}
                to={item.path}
                className={`flex items-center gap-3 px-4 py-3 text-sm font-medium rounded-lg transition-all ${
                  isActive ? activeClass : inactiveClass
                }`}
              >
                <Icon className="w-5 h-5" />
                {item.name}
              </Link>
            );
          })}
        </nav>

        {/* User Info footer */}
        <div className="p-4 border-t border-gray-800/40 bg-gray-900/10">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center text-white font-semibold shadow-lg">
              {user?.full_name?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div className="overflow-hidden">
              <p className="text-sm font-semibold text-white truncate">{user?.full_name}</p>
              <span className={`inline-block text-[10px] px-2 py-0.5 mt-0.5 rounded-full font-bold uppercase tracking-wider ${
                user?.role === 'admin' ? 'bg-red-500/10 text-red-400 border border-red-500/20' : 'bg-green-500/10 text-green-400 border border-green-500/20'
              }`}>
                {user?.role}
              </span>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center gap-2 w-full px-4 py-2.5 text-sm font-medium text-red-400 hover:bg-red-500/10 hover:text-red-300 rounded-lg transition-colors border border-transparent hover:border-red-500/20"
          >
            <LogOut className="w-4 h-4" />
            Logout
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        {/* Header - Mobile & Desktop Bar */}
        <header className="flex items-center justify-between px-6 py-4 border-b border-gray-800/30 glass-panel md:bg-transparent md:border-b-0 md:backdrop-filter-none">
          <div className="flex items-center gap-4">
            <button 
              onClick={() => setMobileMenuOpen(true)} 
              className="md:hidden p-2 hover:bg-gray-800/50 rounded-lg text-gray-400"
            >
              <Menu className="w-6 h-6" />
            </button>
            <h2 className="text-xl font-display font-bold text-white tracking-tight hidden md:block">
              {visibleMenuItems.find(item => item.path === location.pathname)?.name || 'Platform'}
            </h2>
          </div>
          <div className="flex items-center gap-4 md:hidden">
            <div className="flex items-center gap-2">
              <span className={`text-[9px] px-2 py-0.5 rounded-full font-bold uppercase ${
                user?.role === 'admin' ? 'bg-red-500/10 text-red-400 border border-red-500/20' : 'bg-green-500/10 text-green-400 border border-green-500/20'
              }`}>
                {user?.role}
              </span>
            </div>
          </div>
        </header>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="fixed inset-0 z-50 flex md:hidden bg-black/60 backdrop-blur-sm">
            <div className="w-64 glass-panel border-r border-gray-800 flex flex-col h-full animate-fade-in">
              <div className="flex items-center justify-between px-6 py-5 border-b border-gray-800">
                <div className="flex items-center gap-2">
                  <Wallet className="w-5 h-5 text-blue-500" />
                  <span className="font-display font-bold text-white text-sm">EPP PLATFORM</span>
                </div>
                <button onClick={() => setMobileMenuOpen(false)} className="p-1 hover:bg-gray-800 rounded-lg">
                  <X className="w-5 h-5 text-gray-400" />
                </button>
              </div>

              <nav className="flex-1 px-4 py-6 space-y-1">
                {visibleMenuItems.map((item) => {
                  const isActive = location.pathname === item.path;
                  const Icon = item.icon;
                  return (
                    <Link
                      key={item.name}
                      to={item.path}
                      onClick={() => setMobileMenuOpen(false)}
                      className={`flex items-center gap-3 px-4 py-3 text-sm font-medium rounded-lg transition-all ${
                        isActive ? activeClass : inactiveClass
                      }`}
                    >
                      <Icon className="w-5 h-5" />
                      {item.name}
                    </Link>
                  );
                })}
              </nav>

              <div className="p-4 border-t border-gray-800 bg-gray-900/20">
                <p className="text-sm font-semibold text-white truncate mb-2">{user?.full_name}</p>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-2 w-full px-4 py-2 text-sm font-medium text-red-400 hover:bg-red-500/10 rounded-lg transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                  Logout
                </button>
              </div>
            </div>
            <div className="flex-1" onClick={() => setMobileMenuOpen(false)}></div>
          </div>
        )}

        {/* Page Inner Container */}
        <main className="flex-1 p-6 md:p-8 animate-fade-in max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
};

export default Layout;
