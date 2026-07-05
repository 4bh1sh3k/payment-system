import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import { 
  ArrowUpRight, 
  ArrowDownLeft, 
  Send, 
  TrendingUp, 
  TrendingDown, 
  CheckCircle2, 
  AlertCircle,
  Clock,
  ShieldCheck,
  Users,
  Database,
  Search,
  PlusCircle,
  MinusCircle
} from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

const Dashboard = () => {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  // Modal states for user actions
  const [activeModal, setActiveModal] = useState(null); // 'transfer', 'deposit', 'withdraw'
  const [formData, setFormData] = useState({ receiver_account_number: '', amount: '', description: '' });
  const [actionLoading, setActionLoading] = useState(false);
  const [actionSuccess, setActionSuccess] = useState('');
  const [actionError, setActionError] = useState('');

  const fetchStats = async () => {
    try {
      const response = await api.get('/stats/dashboard');
      setStats(response.data);
    } catch (err) {
      setError('Failed to fetch dashboard metrics');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const handleModalClose = () => {
    setActiveModal(null);
    setFormData({ receiver_account_number: '', amount: '', description: '' });
    setActionSuccess('');
    setActionError('');
  };

  const handleActionSubmit = async (e) => {
    e.preventDefault();
    setActionLoading(true);
    setActionError('');
    setActionSuccess('');

    try {
      let endpoint = '';
      let payload = {};

      if (activeModal === 'transfer') {
        endpoint = '/payments/transfer';
        payload = {
          receiver_account_number: formData.receiver_account_number,
          amount: parseFloat(formData.amount),
          description: formData.description
        };
      } else if (activeModal === 'deposit') {
        endpoint = '/payments/deposit';
        payload = {
          amount: parseFloat(formData.amount),
          description: formData.description || 'Mock deposit funding'
        };
      } else if (activeModal === 'withdraw') {
        endpoint = '/payments/withdraw';
        payload = {
          amount: parseFloat(formData.amount),
          description: formData.description || 'Mock withdrawal payout'
        };
      }

      const response = await api.post(endpoint, payload);
      setActionSuccess(`Transaction completed successfully! Ref: ${response.data.reference}`);
      fetchStats(); // Refresh stats
      setTimeout(() => {
        handleModalClose();
      }, 1500);
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Transaction failed. Please try again.');
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center">
        <svg className="animate-spin h-8 w-8 text-blue-500" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
      </div>
    );
  }

  // Helper chart data
  const dummyChartData = [
    { name: 'Mon', value: 400 },
    { name: 'Tue', value: 300 },
    { name: 'Wed', value: 600 },
    { name: 'Thu', value: 800 },
    { name: 'Fri', value: 500 },
    { name: 'Sat', value: 700 },
    { name: 'Sun', value: 900 },
  ];

  if (user?.role === 'admin') {
    const adminMetrics = stats?.metrics;
    return (
      <div className="space-y-8">
        {/* Metric Cards grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="glass-panel p-6 rounded-2xl flex items-center justify-between shadow-xl">
            <div>
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Total platform Users</p>
              <h3 className="text-3xl font-display font-bold text-white mt-2">{adminMetrics?.total_users}</h3>
              <p className="text-[10px] text-red-400 mt-1 font-semibold">{adminMetrics?.frozen_users} Accounts Frozen</p>
            </div>
            <div className="p-3 bg-blue-500/10 rounded-xl text-blue-400">
              <Users className="w-6 h-6" />
            </div>
          </div>

          <div className="glass-panel p-6 rounded-2xl flex items-center justify-between shadow-xl">
            <div>
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Total Ledger Accounts</p>
              <h3 className="text-3xl font-display font-bold text-white mt-2">{adminMetrics?.total_accounts}</h3>
              <p className="text-[10px] text-gray-500 mt-1 font-semibold">1 Account per registered User</p>
            </div>
            <div className="p-3 bg-purple-500/10 rounded-xl text-purple-400">
              <Database className="w-6 h-6" />
            </div>
          </div>

          <div className="glass-panel p-6 rounded-2xl flex items-center justify-between shadow-xl">
            <div>
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Total Completed Volume</p>
              <h3 className="text-3xl font-display font-bold text-white mt-2">
                ${adminMetrics?.total_transaction_volume?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </h3>
              <p className="text-[10px] text-green-400 mt-1 font-semibold">{adminMetrics?.total_completed_count} Completed Txns</p>
            </div>
            <div className="p-3 bg-emerald-500/10 rounded-xl text-emerald-400">
              <TrendingUp className="w-6 h-6" />
            </div>
          </div>

          <div className="glass-panel p-6 rounded-2xl flex items-center justify-between shadow-xl">
            <div>
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Double-Entry Ledger Status</p>
              <h3 className={`text-xl font-display font-bold mt-3.5 flex items-center gap-1.5 ${
                adminMetrics?.ledger_status === 'HEALTHY' ? 'text-green-400' : 'text-red-400'
              }`}>
                <ShieldCheck className="w-5 h-5" />
                {adminMetrics?.ledger_status}
              </h3>
              <p className="text-[10px] text-gray-500 mt-1 font-semibold">
                {adminMetrics?.drifting_accounts_count === 0 ? 'Consistent Balance matching' : `${adminMetrics?.drifting_accounts_count} Drifting Accounts`}
              </p>
            </div>
            <div className={`p-3 rounded-xl ${
              adminMetrics?.ledger_status === 'HEALTHY' ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'
            }`}>
              <ShieldCheck className="w-6 h-6" />
            </div>
          </div>
        </div>

        {/* Global Volume Trend Chart */}
        <div className="glass-panel p-6 rounded-2xl shadow-xl">
          <h3 className="text-lg font-display font-bold text-white mb-6">Platform Processing Performance</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={dummyChartData}>
                <defs>
                  <linearGradient id="adminVolumeGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.2}/>
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0}/>
                  </linearGradient>
                </defs>
                <XAxis dataKey="name" stroke="#4b5563" fontSize={11} tickLine={false} />
                <YAxis stroke="#4b5563" fontSize={11} tickLine={false} />
                <Tooltip contentStyle={{ backgroundColor: '#111827', borderColor: '#1f2937', color: '#f3f4f6' }} />
                <Area type="monotone" dataKey="value" stroke="#3b82f6" strokeWidth={2} fillOpacity={1} fill="url(#adminVolumeGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Recent Audit Trail Log list */}
        <div className="glass-panel p-6 rounded-2xl shadow-xl">
          <h3 className="text-lg font-display font-bold text-white mb-6">Recent Security Audits</h3>
          <div className="flow-root">
            <ul className="-my-5 divide-y divide-gray-800/40">
              {stats?.recent_audits?.map((log, idx) => (
                <li key={idx} className="py-4">
                  <div className="flex items-center space-x-4">
                    <div className="flex-shrink-0">
                      <span className="inline-block p-2 bg-gray-800/60 rounded-lg text-gray-400 text-xs font-semibold">
                        IP: {log.ip_address}
                      </span>
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-semibold text-white truncate">{log.action}</p>
                      <p className="text-xs text-gray-500">{new Date(log.created_at).toLocaleString()}</p>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    );
  }

  // Normal User Dashboard
  const userMetrics = stats?.metrics;
  const mainAccount = stats?.account_details?.[0];

  return (
    <div className="space-y-8">
      {/* Balances Card and quick action buttons */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Gradients-enabled Account balance panel */}
        <div className="lg:col-span-2 bg-gradient-to-tr from-blue-600/90 to-indigo-700/90 p-8 rounded-3xl relative overflow-hidden shadow-2xl flex flex-col justify-between min-h-[220px]">
          {/* Decorative shapes */}
          <div className="absolute -top-12 -right-12 w-48 h-48 bg-white/5 rounded-full pointer-events-none"></div>
          <div className="absolute -bottom-16 -left-16 w-64 h-64 bg-white/5 rounded-full pointer-events-none"></div>

          <div className="flex justify-between items-start z-10">
            <div>
              <p className="text-xs font-bold text-blue-200 uppercase tracking-widest">Available Balance</p>
              <h3 className="text-4xl font-display font-extrabold text-white mt-1">
                ${userMetrics?.total_balance?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </h3>
            </div>
            <span className="px-3 py-1 bg-white/10 text-white rounded-full text-xs font-bold uppercase tracking-wider backdrop-blur-md">
              {mainAccount?.currency || 'USD'}
            </span>
          </div>

          <div className="z-10 flex justify-between items-end border-t border-white/10 pt-4 mt-8">
            <div>
              <p className="text-[10px] text-blue-200 uppercase font-semibold tracking-wider">Account Number</p>
              <p className="text-sm font-semibold text-white tracking-widest mt-0.5">{mainAccount?.account_number || 'GS-XXXXXXXX'}</p>
            </div>
            <div>
              <p className="text-[10px] text-blue-200 uppercase font-semibold tracking-wider text-right">Owner Name</p>
              <p className="text-sm font-semibold text-white mt-0.5">{user?.full_name}</p>
            </div>
          </div>
        </div>

        {/* Quick action control panel */}
        <div className="glass-panel p-6 rounded-3xl flex flex-col justify-center gap-4 shadow-xl">
          <h4 className="text-sm font-bold text-white uppercase tracking-wider mb-2 px-1">Quick Ledger Actions</h4>
          <button
            onClick={() => setActiveModal('transfer')}
            className="flex items-center gap-3 px-5 py-3.5 bg-blue-600 hover:bg-blue-500 rounded-2xl text-white text-sm font-bold shadow-lg shadow-blue-600/10 transition-colors"
          >
            <Send className="w-5 h-5" />
            Transfer Funds
          </button>
          
          <div className="grid grid-cols-2 gap-4">
            <button
              onClick={() => setActiveModal('deposit')}
              className="flex items-center justify-center gap-2 px-4 py-3.5 bg-gray-800 hover:bg-gray-700/80 rounded-2xl text-gray-200 text-sm font-bold border border-gray-700/40 transition-colors"
            >
              <PlusCircle className="w-4 h-4 text-emerald-400" />
              Deposit
            </button>
            <button
              onClick={() => setActiveModal('withdraw')}
              className="flex items-center justify-center gap-2 px-4 py-3.5 bg-gray-800 hover:bg-gray-700/80 rounded-2xl text-gray-200 text-sm font-bold border border-gray-700/40 transition-colors"
            >
              <MinusCircle className="w-4 h-4 text-red-400" />
              Withdraw
            </button>
          </div>
        </div>
      </div>

      {/* Spending performance trends charts */}
      <div className="glass-panel p-6 rounded-3xl shadow-xl">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-display font-bold text-white">Financial Activity Summary</h3>
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500"></span>
              <span className="text-xs text-gray-400">Deposits: ${userMetrics?.total_received_volume}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-red-500"></span>
              <span className="text-xs text-gray-400">Withdrawals/Sent: ${userMetrics?.total_sent_volume}</span>
            </div>
          </div>
        </div>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={dummyChartData}>
              <defs>
                <linearGradient id="userVolumeGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#4f46e5" stopOpacity={0.2}/>
                  <stop offset="95%" stopColor="#4f46e5" stopOpacity={0.0}/>
                </linearGradient>
              </defs>
              <XAxis dataKey="name" stroke="#4b5563" fontSize={11} tickLine={false} />
              <YAxis stroke="#4b5563" fontSize={11} tickLine={false} />
              <Tooltip contentStyle={{ backgroundColor: '#111827', borderColor: '#1f2937', color: '#f3f4f6' }} />
              <Area type="monotone" dataKey="value" stroke="#4f46e5" strokeWidth={2} fillOpacity={1} fill="url(#userVolumeGrad)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Transaction Action Modal Overlay */}
      {activeModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="glass-panel w-full max-w-md rounded-2xl p-6 shadow-2xl animate-fade-in">
            <h3 className="text-xl font-display font-bold text-white mb-4 uppercase tracking-wide">
              {activeModal === 'transfer' ? 'Transfer Funds' : activeModal === 'deposit' ? 'Simulate Deposit' : 'Simulate Withdrawal'}
            </h3>

            {actionError && (
              <div className="flex items-start gap-2.5 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-xs mb-4">
                <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                <span>{actionError}</span>
              </div>
            )}

            {actionSuccess && (
              <div className="flex items-start gap-2.5 p-3 rounded-lg bg-green-500/10 border border-green-500/20 text-green-400 text-xs mb-4">
                <CheckCircle2 className="w-4 h-4 flex-shrink-0 mt-0.5" />
                <span>{actionSuccess}</span>
              </div>
            )}

            <form onSubmit={handleActionSubmit} className="space-y-4">
              {activeModal === 'transfer' && (
                <div>
                  <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1.5">Receiver Account Number</label>
                  <input
                    type="text"
                    required
                    value={formData.receiver_account_number}
                    onChange={(e) => setFormData({ ...formData, receiver_account_number: e.target.value })}
                    className="block w-full rounded-xl bg-gray-900/60 border border-gray-800 px-4 py-2.5 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-blue-500"
                    placeholder="GS-XXXXXXXX"
                  />
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1.5">Amount (USD)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  required
                  value={formData.amount}
                  onChange={(e) => setFormData({ ...formData, amount: e.target.value })}
                  className="block w-full rounded-xl bg-gray-900/60 border border-gray-800 px-4 py-2.5 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-blue-500"
                  placeholder="0.00"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1.5">Description (Optional)</label>
                <input
                  type="text"
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  className="block w-full rounded-xl bg-gray-900/60 border border-gray-800 px-4 py-2.5 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-blue-500"
                  placeholder="Memo"
                />
              </div>

              <div className="flex gap-4 pt-4">
                <button
                  type="button"
                  onClick={handleModalClose}
                  className="flex-1 py-2.5 border border-gray-800 hover:bg-gray-800 text-gray-300 rounded-xl text-sm font-semibold transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="flex-1 py-2.5 bg-blue-600 hover:bg-blue-500 text-white rounded-xl text-sm font-semibold shadow-lg shadow-blue-600/10 disabled:opacity-50 transition-colors"
                >
                  {actionLoading ? 'Processing...' : 'Confirm'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Dashboard;
