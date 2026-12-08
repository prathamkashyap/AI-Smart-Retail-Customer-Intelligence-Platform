import React, { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, KeyRound, ShieldCheck, ShieldOff, UserCheck, UserPlus } from 'lucide-react';
import { api, getApiErrorMessage, getOperatorKey } from '../services/api';

const CustomerRecognition: React.FC = () => {
  const queryClient = useQueryClient();
  const operatorUnlocked = Boolean(getOperatorKey());

  const [newCode, setNewCode] = useState('');
  const [newName, setNewName] = useState('');
  const [checkInCode, setCheckInCode] = useState('');

  const createMutation = useMutation({
    mutationFn: ({ code, name }: { code: string; name: string }) => api.createCustomer(code, name),
    onSuccess: (res) => {
      setCheckInCode(res.customer_code);
      setNewCode('');
      setNewName('');
    },
  });

  const checkInMutation = useMutation({
    mutationFn: (code: string) => api.checkInCustomer(code),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['dashboard-stats'] });
    },
  });

  return (
    <div className="p-4 lg:p-8 max-w-7xl mx-auto space-y-6">
      <div data-tour="customer-status" className="p-6 rounded-2xl glass-panel border-l-2 border-l-amber-400/70 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-amber-400 font-bold text-base">
            <ShieldOff className="w-5 h-5" />
            <h2 className="text-lg text-[var(--text-primary)]">Customer biometrics are disabled</h2>
          </div>
          <span className="px-2.5 py-1 rounded-lg text-xs font-mono bg-rose-500/10 text-rose-400 border border-rose-500/20">
            Biometrics: HTTP 410 Gone
          </span>
        </div>
        <p className="text-sm text-[var(--text-secondary)]">
          Voluntary loyalty check-ins use validated customer codes and require an authorized operator API request.
        </p>
      </div>

      <div data-tour="customer-flow" className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-6 rounded-2xl glass-panel space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2">
              <UserPlus className="w-4 h-4 text-sky-400" />
              Register Voluntary Loyalty Customer
            </h3>
            <span className="text-[11px] font-mono text-[var(--text-secondary)]">POST /api/v1/customers</span>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!newCode.trim() || !newName.trim()) return;
              createMutation.mutate({ code: newCode.trim(), name: newName.trim() });
            }}
            className="space-y-3"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label htmlFor="cust-code" className="text-xs text-[var(--text-secondary)] block mb-1">
                  Customer Code
                </label>
                <input
                  id="cust-code"
                  type="text"
                  value={newCode}
                  onChange={(e) => setNewCode(e.target.value)}
                  placeholder="e.g. CUST-1042"
                  pattern="^[A-Za-z0-9][A-Za-z0-9_-]*$"
                  minLength={3}
                  maxLength={50}
                  disabled={!operatorUnlocked}
                  className="w-full px-3 py-2 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] text-xs font-mono text-[var(--text-primary)] disabled:opacity-50"
                />
              </div>
              <div>
                <label htmlFor="cust-name" className="text-xs text-[var(--text-secondary)] block mb-1">
                  Display Name
                </label>
                <input
                  id="cust-name"
                  type="text"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="e.g. Alex Rivera"
                  minLength={1}
                  maxLength={100}
                  disabled={!operatorUnlocked}
                  className="w-full px-3 py-2 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] text-xs text-[var(--text-primary)] disabled:opacity-50"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={!operatorUnlocked || createMutation.isPending || !newCode.trim() || !newName.trim()}
              className="w-full py-2.5 rounded-xl prism-btn disabled:opacity-45 text-xs font-semibold flex items-center justify-center gap-2 transition"
            >
              <UserPlus className="w-3.5 h-3.5" />
              <span>{createMutation.isPending ? 'Registering...' : 'Register Loyalty Customer'}</span>
            </button>
          </form>

          {createMutation.isSuccess && (
            <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>
                Registered <span className="font-mono font-bold">{createMutation.data.customer_code}</span> ({createMutation.data.name}).
              </span>
            </div>
          )}

          {createMutation.isError && (
            <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs">
              {getApiErrorMessage(createMutation.error, 'Could not register customer.')}
            </div>
          )}
        </div>

        <div className="p-6 rounded-2xl glass-panel space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2">
              <UserCheck className="w-4 h-4 text-emerald-400" />
              Record Voluntary Check-In
            </h3>
            <span className="text-[11px] font-mono text-[var(--text-secondary)]">Idempotency-Key protected</span>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!checkInCode.trim()) return;
              checkInMutation.mutate(checkInCode.trim());
            }}
            className="space-y-3"
          >
            <div>
              <label htmlFor="checkin-code" className="text-xs text-[var(--text-secondary)] block mb-1">
                Verified Customer Code
              </label>
              <input
                id="checkin-code"
                type="text"
                value={checkInCode}
                onChange={(e) => setCheckInCode(e.target.value)}
                placeholder="Enter registered code (e.g. CUST-1042)"
                disabled={!operatorUnlocked}
                className="w-full px-3 py-2 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] text-xs font-mono text-[var(--text-primary)] disabled:opacity-50"
              />
            </div>

            <button
              type="submit"
              disabled={!operatorUnlocked || checkInMutation.isPending || !checkInCode.trim()}
              className="w-full py-2.5 rounded-xl prism-btn disabled:opacity-45 text-xs font-semibold flex items-center justify-center gap-2 transition"
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>{checkInMutation.isPending ? 'Recording Check-In...' : 'Record Loyalty Check-In'}</span>
            </button>
          </form>

          {!operatorUnlocked && (
            <div className="p-3 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] text-xs text-[var(--text-secondary)] flex items-center gap-2">
              <KeyRound className="w-4 h-4 text-sky-400 shrink-0" />
              <span>Use Operator Sign-In in the header to unlock live customer registration and check-ins.</span>
            </div>
          )}

          {checkInMutation.isSuccess && (
            <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>
                Visit #{checkInMutation.data.id} logged for <span className="font-mono font-bold">{checkInMutation.data.customer_code}</span>. Overview visit counts updated.
              </span>
            </div>
          )}

          {checkInMutation.isError && (
            <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs">
              {getApiErrorMessage(checkInMutation.error, 'Could not record customer check-in.')}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default CustomerRecognition;
