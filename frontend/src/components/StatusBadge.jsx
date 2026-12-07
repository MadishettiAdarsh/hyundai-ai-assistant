import React from 'react';
import { CheckCircle2, Clock, AlertTriangle, Loader2 } from 'lucide-react';

const STATUS_STYLES = {
  completed: {
    bg: 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300',
    label: 'Processed',
    icon: CheckCircle2,
  },
  processing: {
    bg: 'bg-blue-500/15 border-blue-500/30 text-blue-300',
    label: 'Processing',
    icon: Loader2,
    spin: true,
  },
  pending: {
    bg: 'bg-amber-500/15 border-amber-500/30 text-amber-300',
    label: 'Pending',
    icon: Clock,
  },
  failed: {
    bg: 'bg-red-500/15 border-red-500/30 text-red-300',
    label: 'Failed',
    icon: AlertTriangle,
  },
};

export default function StatusBadge({ status }) {
  const cfg = STATUS_STYLES[status] || STATUS_STYLES.pending;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${cfg.bg}`}
    >
      <Icon className={`w-3.5 h-3.5 ${cfg.spin ? 'animate-spin' : ''}`} />
      {cfg.label}
    </span>
  );
}
