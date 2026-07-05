import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { 
  Search, 
  ArrowUpRight, 
  ArrowDownLeft, 
  CheckCircle2, 
  AlertCircle, 
  Clock,
  ChevronLeft,
  ChevronRight,
  Filter
} from 'lucide-react';

const Transactions = () => {
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(0);
  const limit = 10;
  
  const fetchTransactions = async () => {
    setLoading(true);
    try {
      const response = await api.get('/accounts/me/transactions', {
        params: {
          limit,
          offset: page * limit,
          status: status || undefined,
          search: search || undefined
        }
      });
      setTransactions(response.data);
    } catch (err) {
      console.error('Failed to load transaction history');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTransactions();
  }, [page, status]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(0);
    fetchTransactions();
  };

  const getStatusBadge = (statusName) => {
    switch (statusName) {
      case 'COMPLETED':
        return (
          <span className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-full font-bold bg-green-500/10 text-green-400 border border-green-500/20">
            <CheckCircle2 className="w-3 h-3" />
            Success
          </span>
        );
      case 'REJECTED':
        return (
          <span className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-full font-bold bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <AlertCircle className="w-3 h-3" />
            Rejected
          </span>
        );
      case 'FAILED':
        return (
          <span className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-full font-bold bg-red-500/10 text-red-400 border border-red-500/20">
            <AlertCircle className="w-3 h-3" />
            Failed
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-full font-bold bg-blue-500/10 text-blue-400 border border-blue-500/20">
            <Clock className="w-3 h-3" />
            Pending
          </span>
        );
    }
  };

  return (
    <div className="space-y-6">
      {/* Filtering Options header */}
      <div className="glass-panel p-4 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-xl">
        <form onSubmit={handleSearchSubmit} className="flex-1 max-w-md relative">
          <input
            type="text"
            placeholder="Search reference or description..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="block w-full rounded-xl bg-gray-900/60 border border-gray-800/80 pl-11 pr-4 py-2.5 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 transition-colors"
          />
          <button type="submit" className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300">
            <Search className="w-4.5 h-4.5" />
          </button>
        </form>

        <div className="flex items-center gap-3">
          <Filter className="w-4 h-4 text-gray-500 hidden sm:block" />
          <div className="flex flex-wrap gap-2">
            {[
              { label: 'All History', value: '' },
              { label: 'Completed', value: 'COMPLETED' },
              { label: 'Rejected', value: 'REJECTED' },
              { label: 'Failed', value: 'FAILED' }
            ].map(tab => (
              <button
                key={tab.label}
                onClick={() => { setStatus(tab.value); setPage(0); }}
                className={`text-xs font-semibold px-4 py-2 rounded-xl transition-all border ${
                  status === tab.value 
                    ? 'bg-blue-600 border-blue-500 text-white shadow-lg shadow-blue-600/10' 
                    : 'bg-gray-800/40 border-gray-800 text-gray-400 hover:text-gray-200'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Transaction List Table */}
      <div className="glass-panel rounded-2xl overflow-hidden shadow-xl">
        {loading ? (
          <div className="flex items-center justify-center py-24">
            <svg className="animate-spin h-8 w-8 text-blue-500" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
          </div>
        ) : transactions.length === 0 ? (
          <div className="text-center py-24 text-gray-500">
            <p className="text-sm">No transaction matches found.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-gray-800/60 bg-gray-900/10">
                  <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Type</th>
                  <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Reference</th>
                  <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Description</th>
                  <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest">Date</th>
                  <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest text-right">Amount</th>
                  <th className="px-6 py-4 text-xs font-bold text-gray-500 uppercase tracking-widest text-center">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800/40">
                {transactions.map((txn) => {
                  const isWithdrawal = txn.sender_account_id && !txn.receiver_account_id;
                  const isDeposit = !txn.sender_account_id && txn.receiver_account_id;
                  
                  return (
                    <tr key={txn.id} className="hover:bg-gray-800/10 transition-colors">
                      <td className="px-6 py-4.5">
                        <div className="flex items-center gap-2">
                          <div className={`p-2 rounded-lg ${
                            isDeposit ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'
                          }`}>
                            {isDeposit ? <ArrowDownLeft className="w-4 h-4" /> : <ArrowUpRight className="w-4 h-4" />}
                          </div>
                          <span className="text-sm font-semibold text-white">
                            {isDeposit ? 'Deposit' : isWithdrawal ? 'Withdraw' : 'Transfer'}
                          </span>
                        </div>
                      </td>
                      <td className="px-6 py-4.5 font-mono text-xs text-gray-400 tracking-wide">{txn.reference}</td>
                      <td className="px-6 py-4.5 text-sm text-gray-300">{txn.description}</td>
                      <td className="px-6 py-4.5 text-xs text-gray-500">{new Date(txn.created_at).toLocaleString()}</td>
                      <td className={`px-6 py-4.5 text-sm font-bold text-right ${
                        isDeposit ? 'text-green-400' : 'text-red-400'
                      }`}>
                        {isDeposit ? '+' : '-'}${parseFloat(txn.amount).toFixed(2)}
                      </td>
                      <td className="px-6 py-4.5 text-center">{getStatusBadge(txn.status)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Pagination controls footer */}
      {transactions.length > 0 && (
        <div className="flex items-center justify-between px-2">
          <p className="text-xs text-gray-500">Page {page + 1}</p>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPage(p => Math.max(0, p - 1))}
              disabled={page === 0}
              className="p-2 bg-gray-800/40 hover:bg-gray-800 text-gray-400 disabled:opacity-30 rounded-xl transition-colors border border-gray-800"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              onClick={() => {
                if (transactions.length === limit) setPage(p => p + 1);
              }}
              disabled={transactions.length < limit}
              className="p-2 bg-gray-800/40 hover:bg-gray-800 text-gray-400 disabled:opacity-30 rounded-xl transition-colors border border-gray-800"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default Transactions;
