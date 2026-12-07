import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  CheckCircle2,
  Car,
  MessageSquare,
  GitCompareArrows,
  Compass,
  UploadCloud,
  ArrowRight,
  Loader2,
  AlertCircle,
} from 'lucide-react';
import { chatApi, documentsApi, extractErrorMessage } from '../services/api';

export default function DashboardPage() {
  const [documents, setDocuments] = useState([]);
  const [availableModels, setAvailableModels] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadDashboard() {
      setLoading(true);
      setError('');
      try {
        const [docsRes, convsRes] = await Promise.all([
          documentsApi.list(),
          chatApi.listConversations(),
        ]);
        if (!active) return;
        setDocuments(docsRes.documents || []);
        setAvailableModels(docsRes.available_models || []);
        setConversations(convsRes.conversations || []);
      } catch (err) {
        if (active) setError(extractErrorMessage(err, 'Failed to load dashboard overview.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    loadDashboard();
    return () => {
      active = false;
    };
  }, []);

  const processedCount = documents.filter((d) => d.processing_status === 'completed').length;

  const stats = [
    {
      label: 'Total Uploaded Brochures',
      value: documents.length,
      icon: FileText,
      accent: 'text-blue-400 bg-blue-500/15 border-blue-500/30',
    },
    {
      label: 'Processed Documents',
      value: processedCount,
      icon: CheckCircle2,
      accent: 'text-emerald-400 bg-emerald-500/15 border-emerald-500/30',
    },
    {
      label: 'Available Vehicle Models',
      value: availableModels.length,
      icon: Car,
      accent: 'text-hyundai-red bg-hyundai-red/15 border-hyundai-red/30',
    },
    {
      label: 'Consultations Saved',
      value: conversations.length,
      icon: MessageSquare,
      accent: 'text-purple-400 bg-purple-500/15 border-purple-500/30',
    },
  ];

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Hyundai SmartDrive <span className="text-hyundai-red">Dashboard</span>
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Monitor brochure indexing, launch AI consultations, compare vehicles, and recommend models.
          </p>
        </div>
        <Link
          to="/documents"
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-hyundai-red hover:bg-hyundai-redHover text-white text-sm font-semibold transition-colors shadow-lg shadow-hyundai-red/20"
        >
          <UploadCloud className="w-4 h-4" />
          Upload Brochure PDF
        </Link>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-500/15 border border-red-500/30 text-red-200 text-sm flex items-center gap-2.5">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.label}
              className="bg-navy-900 border border-navy-700/80 rounded-2xl p-5 flex items-center justify-between"
            >
              <div>
                <p className="text-xs font-medium text-slate-400">{stat.label}</p>
                <p className="text-3xl font-bold text-white mt-2">
                  {loading ? <Loader2 className="w-6 h-6 animate-spin text-slate-500" /> : stat.value}
                </p>
              </div>
              <div className={`w-12 h-12 rounded-xl border flex items-center justify-center ${stat.accent}`}>
                <Icon className="w-6 h-6" />
              </div>
            </div>
          );
        })}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Link
          to="/chat"
          className="group bg-navy-900 hover:bg-navy-800/90 border border-navy-700/80 hover:border-hyundai-red/50 rounded-2xl p-6 transition-all"
        >
          <div className="w-11 h-11 rounded-xl bg-hyundai-red/15 text-hyundai-red flex items-center justify-center mb-4">
            <MessageSquare className="w-5 h-5" />
          </div>
          <h2 className="text-base font-semibold text-white flex items-center justify-between">
            Ask AI Consultant
            <ArrowRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
          </h2>
          <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
            Query Alcazar features, engine specs, or follow-up questions with exact brochure page citations.
          </p>
        </Link>

        <Link
          to="/compare"
          className="group bg-navy-900 hover:bg-navy-800/90 border border-navy-700/80 hover:border-blue-500/50 rounded-2xl p-6 transition-all"
        >
          <div className="w-11 h-11 rounded-xl bg-blue-500/15 text-blue-400 flex items-center justify-center mb-4">
            <GitCompareArrows className="w-5 h-5" />
          </div>
          <h2 className="text-base font-semibold text-white flex items-center justify-between">
            Compare Models & Variants
            <ArrowRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
          </h2>
          <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
            Side-by-side comparison of Alcazar vs Creta, i20 vs Aura, or Alcazar variants.
          </p>
        </Link>

        <Link
          to="/recommend"
          className="group bg-navy-900 hover:bg-navy-800/90 border border-navy-700/80 hover:border-emerald-500/50 rounded-2xl p-6 transition-all"
        >
          <div className="w-11 h-11 rounded-xl bg-emerald-500/15 text-emerald-400 flex items-center justify-center mb-4">
            <Compass className="w-5 h-5" />
          </div>
          <h2 className="text-base font-semibold text-white flex items-center justify-between">
            Vehicle Recommendation
            <ArrowRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
          </h2>
          <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
            Match family size, seating, highway usage, safety, and tech preferences to the right Hyundai.
          </p>
        </Link>
      </div>

      {/* Bottom Grid: Available Models & Recent Conversations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Available Vehicle Models */}
        <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-white">Available Vehicle Models</h2>
            <Link to="/documents" className="text-xs text-hyundai-red hover:underline font-medium">
              Manage Docs
            </Link>
          </div>
          {loading ? (
            <div className="py-8 flex justify-center">
              <Loader2 className="w-6 h-6 animate-spin text-slate-400" />
            </div>
          ) : availableModels.length === 0 ? (
            <div className="py-8 text-center text-sm text-slate-400">
              No processed vehicle models yet. Upload Hyundai PDF brochures to get started.
            </div>
          ) : (
            <div className="flex flex-wrap gap-2.5">
              {availableModels.map((model) => {
                const count = documents.filter(
                  (d) => d.vehicle_model === model && d.processing_status === 'completed'
                ).length;
                return (
                  <Link
                    key={model}
                    to={`/chat?model=${encodeURIComponent(model)}`}
                    className="px-3.5 py-2 rounded-xl bg-navy-950 border border-navy-700 hover:border-hyundai-red/50 text-sm text-slate-200 flex items-center gap-2 transition-colors"
                  >
                    <Car className="w-4 h-4 text-hyundai-red" />
                    <span className="font-medium">{model}</span>
                    <span className="text-xs px-1.5 py-0.5 rounded bg-navy-800 text-slate-400">
                      {count} PDF{count > 1 ? 's' : ''}
                    </span>
                  </Link>
                );
              })}
            </div>
          )}
        </div>

        {/* Recent Conversations */}
        <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-white">Recent Conversations</h2>
            <Link to="/chat" className="text-xs text-hyundai-red hover:underline font-medium">
              Open Chat
            </Link>
          </div>
          {loading ? (
            <div className="py-8 flex justify-center">
              <Loader2 className="w-6 h-6 animate-spin text-slate-400" />
            </div>
          ) : conversations.length === 0 ? (
            <div className="py-8 text-center text-sm text-slate-400">
              No conversations yet. Start asking questions in AI Consultant Chat.
            </div>
          ) : (
            <div className="space-y-2.5">
              {conversations.slice(0, 5).map((conv) => (
                <Link
                  key={conv.id}
                  to={`/chat/${conv.id}`}
                  className="flex items-center justify-between p-3 rounded-xl bg-navy-950/70 hover:bg-navy-800 border border-navy-700/70 transition-colors"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <MessageSquare className="w-4 h-4 text-blue-400 shrink-0" />
                    <span className="text-sm text-slate-200 truncate font-medium">
                      {conv.title}
                    </span>
                  </div>
                  <span className="text-xs text-slate-500 shrink-0 ml-3">
                    {new Date(conv.updated_at).toLocaleDateString()}
                  </span>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
