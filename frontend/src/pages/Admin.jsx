import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { 
  Users, 
  ShieldAlert, 
  FileText, 
  CheckCircle, 
  AlertTriangle,
  Play,
  UserX,
  UserCheck,
  Search,
  Filter
} from 'lucide-react';

const Admin = () => {
  const [activeTab, setActiveTab] = useState('users'); // 'users', 'audit', 'ledger'
  const [users, setUsers] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [ledgerReport, setLedgerReport] = useState(null);
  
  // Loading states
  const [usersLoading, setUsersLoading] = useState(true);
  const [auditLoading, setAuditLoading] = useState(true);
  const [ledgerLoading, setLedgerLoading] = useState(false);
  const [toggleLoading, setToggleLoading] = useState(null); // stores user_id being toggled

  // Search & Filter states
  const [searchUser, setSearchUser] = useState('');
  const [auditActionFilter, setAuditActionFilter] = useState('');

  const fetchUsers = async () => {
    setUsersLoading(true);
    try {
      const response = await api.get('/admin/users', {
        params: { search: searchUser || undefined }
      });
      setUsers(response.data);
    } catch (err) {
      console.error('Failed to load users');
    } finally {
      setUsersLoading(false);
    }
  };

  const fetchAuditLogs = async () => {
    setAuditLoading(true);
    try {
      const response = await api.get('/admin/audit-logs', {
        params: { action: auditActionFilter || undefined }
      });
      setAuditLogs(response.data);
    } catch (err) {
      console.error('Failed to load audit logs');
    } finally {
      setAuditLoading(false);
    }
  };

  const runLedgerCheck = async () => {
    setLedgerLoading(true);
    try {
      const response = await api.get('/admin/ledger-check');
      setLedgerReport(response.data);
    } catch (err) {
      console.error('Failed to execute ledger audit');
    } finally {
      setLedgerLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'users') fetchUsers();
    if (activeTab === 'audit') fetchAuditLogs();
  }, [activeTab, auditActionFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchUsers();
  };

  const toggleUserStatus = async (userId, currentActive) => {
    setToggleLoading(userId);
    try {
      await api.put(`/admin/users/${userId}/status?active=${!currentActive}`);
      fetchUsers();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to update user status');
    } finally {
      setToggleLoading(null);
    }
  };

  return (
    <div className="space-y-8">
      {/* Tabs navigation header */}
      <div className="flex border-b border-gray-800/80">
        {[
          { id: 'users', label: 'User Management', icon: Users },
          { id: 'audit', label: 'Audit Trail logs', icon: FileText },
          { id: 'ledger', label: 'Ledger Integrity Auditor', icon: ShieldAlert }
        ].map(tab => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-6 py-4 border-b-2 text-sm font-semibold tracking-wide transition-all ${
                activeTab === tab.id
                  ? 'border-blue-500 text-blue-400 bg-blue-600/5'
                  : 'border-transparent text-gray-500 hover:text-gray-300'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* User Management View */}
      {activeTab === 'users' && (
        <div className="space-y-6">
          <div className="glass-panel p-4 rounded-2xl flex items-center shadow-md">
            <form onSubmit={handleSearchSubmit} className="flex-1 max-w-md relative">
              <input
                type="text"
                placeholder="Search user name or email..."
                value={searchUser}
                onChange={(e) => setSearchUser(e.target.value)}
                className="block w-full rounded-xl bg-gray-900/60 border border-gray-800 pl-11 pr-4 py-2.5 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-blue-500"
              />
              <button type="submit" className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300">
                <Search className="w-4 h-4" />
              </button>
            </form>
          </div>

          <div className="glass-panel rounded-2xl overflow-hidden shadow-xl">
            {usersLoading ? (
              <div className="flex items-center justify-center py-20">
                <svg className="animate-spin h-8 w-8 text-blue-500" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-gray-800/80 bg-gray-900/10">
                      <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Full Name</th>
                      <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Email Address</th>
                      <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Role</th>
                      <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Status</th>
                      <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest text-center">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-800/40">
                    {users.map(u => (
                      <tr key={u.id} className="hover:bg-gray-800/5 transition-colors">
                        <td className="px-6 py-4 text-sm font-semibold text-white">{u.full_name}</td>
                        <td className="px-6 py-4 text-sm text-gray-400">{u.email}</td>
                        <td className="px-6 py-4">
                          <span className={`text-[10px] px-2.5 py-0.5 rounded-full font-bold uppercase tracking-wider ${
                            u.role === 'admin' ? 'bg-red-500/10 text-red-400 border border-red-500/20' : 'bg-blue-500/10 text-blue-400 border border-blue-500/20'
                          }`}>
                            {u.role}
                          </span>
                        </td>
                        <td className="px-6 py-4">
                          <span className={`inline-flex items-center gap-1.5 text-xs font-semibold ${
                            u.is_active ? 'text-green-400' : 'text-red-400'
                          }`}>
                            <span className={`w-2 h-2 rounded-full ${u.is_active ? 'bg-green-500' : 'bg-red-500'}`}></span>
                            {u.is_active ? 'Active' : 'Frozen'}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-center">
                          <button
                            onClick={() => toggleUserStatus(u.id, u.is_active)}
                            disabled={toggleLoading === u.id}
                            className={`inline-flex items-center gap-1 text-xs px-3.5 py-1.5 rounded-xl font-bold transition-all border ${
                              u.is_active
                                ? 'bg-red-500/10 border-red-500/20 text-red-400 hover:bg-red-500 hover:text-white hover:shadow-lg hover:shadow-red-500/10'
                                : 'bg-green-500/10 border-green-500/20 text-green-400 hover:bg-green-500 hover:text-white hover:shadow-lg hover:shadow-green-500/10'
                            } disabled:opacity-30`}
                          >
                            {u.is_active ? <UserX className="w-3.5 h-3.5" /> : <UserCheck className="w-3.5 h-3.5" />}
                            {u.is_active ? 'Freeze Account' : 'Activate Account'}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Audit Trail Logs View */}
      {activeTab === 'audit' && (
        <div className="space-y-6">
          <div className="glass-panel p-4 rounded-2xl flex items-center gap-4 shadow-md">
            <Filter className="w-4 h-4 text-gray-500" />
            <select
              value={auditActionFilter}
              onChange={(e) => setAuditActionFilter(e.target.value)}
              className="rounded-xl bg-gray-900/60 border border-gray-800 px-4 py-2 text-sm text-gray-300 focus:outline-none focus:border-blue-500"
            >
              <option value="">All Security Actions</option>
              <option value="LOGIN_SUCCESS">LOGIN_SUCCESS</option>
              <option value="LOGIN_FAILED">LOGIN_FAILED</option>
              <option value="REGISTER_SUCCESS">REGISTER_SUCCESS</option>
              <option value="TRANSFER_COMPLETED">TRANSFER_COMPLETED</option>
              <option value="TRANSFER_BLOCKED_FRAUD">TRANSFER_BLOCKED_FRAUD</option>
              <option value="TRANSFER_SUSPICIOUS">TRANSFER_SUSPICIOUS</option>
              <option value="ACCOUNT_FROZEN">ACCOUNT_FROZEN</option>
              <option value="ACCOUNT_ACTIVATED">ACCOUNT_ACTIVATED</option>
            </select>
          </div>

          <div className="glass-panel rounded-2xl overflow-hidden shadow-xl">
            {auditLoading ? (
              <div className="flex items-center justify-center py-20">
                <svg className="animate-spin h-8 w-8 text-blue-500" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-gray-800/80 bg-gray-900/10">
                      <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Date</th>
                      <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">IP Address</th>
                      <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Action</th>
                      <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Metadata/Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-800/40 text-sm">
                    {auditLogs.map(log => (
                      <tr key={log.id} className="hover:bg-gray-800/5 transition-colors">
                        <td className="px-6 py-4 text-xs text-gray-500">{new Date(log.created_at).toLocaleString()}</td>
                        <td className="px-6 py-4 font-mono text-xs text-gray-400">{log.ip_address}</td>
                        <td className="px-6 py-4">
                          <span className={`font-semibold ${
                            log.action.includes('FAILED') || log.action.includes('BLOCKED') || log.action.includes('SUSPICIOUS') || log.action.includes('FROZEN')
                              ? 'text-red-400'
                              : 'text-green-400'
                          }`}>
                            {log.action}
                          </span>
                        </td>
                        <td className="px-6 py-4 font-mono text-xs text-gray-400 max-w-md truncate">
                          {JSON.stringify(log.details)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Ledger Integrity Auditor View */}
      {activeTab === 'ledger' && (
        <div className="space-y-6">
          <div className="glass-panel p-6 rounded-3xl shadow-xl flex items-center justify-between">
            <div>
              <h3 className="text-lg font-display font-bold text-white mb-2">Ledger Double-Entry Audit Engine</h3>
              <p className="text-sm text-gray-500 max-w-xl">
                Triggers database-wide validation checks, comparing user balances against historical transaction sums (`SUM(CREDIT) - SUM(DEBIT)`) and verifying credit/debit transaction parity.
              </p>
            </div>
            <button
              onClick={runLedgerCheck}
              disabled={ledgerLoading}
              className="flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white rounded-xl text-sm font-bold shadow-lg shadow-blue-600/10 disabled:opacity-50 transition-colors"
            >
              <Play className="w-4 h-4 fill-white" />
              {ledgerLoading ? 'Running Auditor...' : 'Run Ledger Audit'}
            </button>
          </div>

          {/* Audit Result Report Card */}
          {ledgerReport && (
            <div className="glass-panel p-8 rounded-3xl shadow-xl space-y-6 animate-fade-in">
              <div className="flex items-center gap-4">
                {ledgerReport.is_healthy ? (
                  <div className="p-3 bg-green-500/10 text-green-400 rounded-full border border-green-500/20">
                    <CheckCircle className="w-10 h-10" />
                  </div>
                ) : (
                  <div className="p-3 bg-red-500/10 text-red-400 rounded-full border border-red-500/20">
                    <AlertTriangle className="w-10 h-10" />
                  </div>
                )}
                <div>
                  <h4 className="text-2xl font-display font-bold text-white">
                    {ledgerReport.is_healthy ? 'Ledger Balance Consistent' : 'Drift Detected in Balances'}
                  </h4>
                  <p className="text-sm text-gray-500">
                    Checked {ledgerReport.total_accounts_checked} ledger accounts.
                  </p>
                </div>
              </div>

              {/* Parity Stats Grid */}
              <div className="grid grid-cols-3 gap-6 pt-4 border-t border-gray-800/40">
                <div className="text-center p-4 bg-gray-900/30 rounded-2xl border border-gray-800/40">
                  <span className="text-[10px] text-gray-500 font-bold uppercase tracking-wider">Unbalanced Txns</span>
                  <p className={`text-2xl font-display font-bold mt-1 ${
                    ledgerReport.unbalanced_transactions_count > 0 ? 'text-red-400' : 'text-white'
                  }`}>
                    {ledgerReport.unbalanced_transactions_count}
                  </p>
                </div>
                <div className="text-center p-4 bg-gray-900/30 rounded-2xl border border-gray-800/40">
                  <span className="text-[10px] text-gray-500 font-bold uppercase tracking-wider">Drifting Accounts</span>
                  <p className={`text-2xl font-display font-bold mt-1 ${
                    ledgerReport.drifting_accounts_count > 0 ? 'text-red-400' : 'text-white'
                  }`}>
                    {ledgerReport.drifting_accounts_count}
                  </p>
                </div>
                <div className="text-center p-4 bg-gray-900/30 rounded-2xl border border-gray-800/40">
                  <span className="text-[10px] text-gray-500 font-bold uppercase tracking-wider">Ledger Health Score</span>
                  <p className={`text-2xl font-display font-bold mt-1 ${
                    ledgerReport.is_healthy ? 'text-green-400' : 'text-red-400'
                  }`}>
                    {ledgerReport.is_healthy ? '100%' : 'Critical Drift'}
                  </p>
                </div>
              </div>

              {/* Discrepancies Table */}
              {!ledgerReport.is_healthy && ledgerReport.drifts.length > 0 && (
                <div className="space-y-4 pt-4 border-t border-gray-800/40">
                  <h5 className="text-sm font-bold text-white uppercase tracking-wider">Detailed Balance Drift Audit Logs</h5>
                  <div className="overflow-x-auto border border-red-500/20 rounded-2xl bg-red-500/5">
                    <table className="w-full text-left border-collapse text-xs">
                      <thead>
                        <tr className="border-b border-red-500/10 bg-red-500/5 font-semibold text-red-300">
                          <th className="px-5 py-3">Account Number</th>
                          <th className="px-5 py-3 text-right">Stored Balance</th>
                          <th className="px-5 py-3 text-right">Computed Balance</th>
                          <th className="px-5 py-3 text-right">Discrepancy (Drift)</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-red-500/10 text-gray-300 font-mono">
                        {ledgerReport.drifts.map(drift => (
                          <tr key={drift.account_id}>
                            <td className="px-5 py-3">{drift.account_number}</td>
                            <td className="px-5 py-3 text-right">${parseFloat(drift.stored_balance).toFixed(2)}</td>
                            <td className="px-5 py-3 text-right">${parseFloat(drift.computed_balance).toFixed(2)}</td>
                            <td className="px-5 py-3 text-right text-red-400 font-bold">${parseFloat(drift.drift).toFixed(2)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default Admin;
