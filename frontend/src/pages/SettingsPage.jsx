import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  User,
  Mail,
  Shield,
  LogOut,
  CheckCircle2,
  XCircle,
  Server,
  Loader2,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { systemApi } from '../services/api';

export default function SettingsPage() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [health, setHealth] = useState(null);
  const [healthLoading, setHealthLoading] = useState(true);
  const [healthError, setHealthError] = useState('');

  useEffect(() => {
    systemApi
      .health()
      .then((res) => setHealth(res))
      .catch(() => setHealthError('Unable to reach backend /health endpoint.'))
      .finally(() => setHealthLoading(false));
  }, []);

  const handleLogout = async () => {
    await signOut();
    navigate('/login');
  };

  const fullName = user?.user_metadata?.full_name || 'Not set';

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Account & Settings</h1>
        <p className="text-sm text-slate-400 mt-1">
          Manage your consultant profile, session security, and backend integration status.
        </p>
      </div>

      {/* User Profile Card */}
      <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6 space-y-5">
        <h2 className="text-base font-semibold text-white">Consultant Profile</h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div className="p-4 rounded-xl bg-navy-950/70 border border-navy-800">
            <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
              <User className="w-3.5 h-3.5 text-hyundai-red" />
              Full Name
            </div>
            <p className="font-semibold text-white">{fullName}</p>
          </div>

          <div className="p-4 rounded-xl bg-navy-950/70 border border-navy-800">
            <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
              <Mail className="w-3.5 h-3.5 text-blue-400" />
              Email Address
            </div>
            <p className="font-semibold text-white break-all">{user?.email || '—'}</p>
          </div>

          <div className="p-4 rounded-xl bg-navy-950/70 border border-navy-800 sm:col-span-2">
            <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
              <Shield className="w-3.5 h-3.5 text-emerald-400" />
              Authenticated User ID (Supabase UUID)
            </div>
            <p className="font-mono text-xs text-slate-300 break-all">{user?.id || '—'}</p>
          </div>
        </div>
      </div>

      {/* System Integration Status */}
      <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Server className="w-4 h-4 text-blue-400" />
          <h2 className="text-base font-semibold text-white">Backend Service & RAG Status</h2>
        </div>

        {healthLoading ? (
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Loader2 className="w-4 h-4 animate-spin" />
            Checking backend connectivity...
          </div>
        ) : healthError ? (
          <p className="text-xs text-red-300">{healthError}</p>
        ) : (
          <div className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              {[
                {
                  label: 'Supabase DB & Storage',
                  ok: health?.integrations?.supabase_configured,
                },
                {
                  label: 'Google Gemini API (Free Tier)',
                  ok: health?.integrations?.gemini_configured,
                },
                {
                  label: 'Gemini Embeddings (1536-dim)',
                  ok: health?.integrations?.gemini_embeddings_configured,
                },
              ].map((item) => (
                <div
                  key={item.label}
                  className="p-3.5 rounded-xl bg-navy-950/70 border border-navy-800 flex items-center justify-between"
                >
                  <span className="text-slate-300 font-medium">{item.label}</span>
                  {item.ok ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                  ) : (
                    <XCircle className="w-4 h-4 text-amber-400 shrink-0" />
                  )}
                </div>
              ))}
            </div>
            {health?.models && (
              <p className="text-[11px] text-slate-400">
                Active Free-Tier Models: <span className="text-slate-200">{health.models.generation_model}</span> · Embeddings:{' '}
                <span className="text-slate-200">
                  {health.models.embedding_model} ({health.models.embedding_dimensions}-dim)
                </span>
              </p>
            )}
          </div>
        )}
      </div>

      {/* Session Actions */}
      <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-semibold text-white">Session Management</h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Sign out of SmartDrive AI on this device.
          </p>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="px-5 py-2.5 rounded-xl bg-hyundai-red hover:bg-hyundai-redHover text-white text-sm font-semibold inline-flex items-center justify-center gap-2 transition-colors"
        >
          <LogOut className="w-4 h-4" />
          Logout
        </button>
      </div>
    </div>
  );
}
