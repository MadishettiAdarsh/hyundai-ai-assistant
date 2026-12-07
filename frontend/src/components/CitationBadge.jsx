import React, { useState } from 'react';
import { FileText, ChevronDown, ChevronUp } from 'lucide-react';

export default function CitationBadge({ citation, index }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="bg-navy-900/90 border border-navy-700/80 rounded-lg overflow-hidden text-xs">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="w-full flex items-center justify-between gap-2 px-3 py-2 hover:bg-navy-800/80 transition-colors text-left"
      >
        <div className="flex items-center gap-2 min-w-0">
          <span className="inline-flex items-center justify-center w-5 h-5 rounded bg-hyundai-red/20 text-hyundai-red font-semibold shrink-0">
            {index + 1}
          </span>
          <FileText className="w-3.5 h-3.5 text-blue-400 shrink-0" />
          <span className="font-medium text-slate-100 truncate">{citation.filename}</span>
          <span className="px-1.5 py-0.5 rounded bg-navy-700 text-slate-300 shrink-0">
            {citation.vehicle_model}
          </span>
          <span className="px-1.5 py-0.5 rounded bg-blue-500/15 text-blue-300 font-medium shrink-0">
            Page {citation.page_number}
          </span>
        </div>
        <div className="flex items-center gap-2 shrink-0 text-slate-400">
          <span>{Math.round((citation.similarity || 0) * 100)}% match</span>
          {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        </div>
      </button>
      {expanded && citation.excerpt && (
        <div className="px-3 py-2.5 border-t border-navy-700/70 bg-navy-950/60 text-slate-300 leading-relaxed whitespace-pre-wrap">
          {citation.excerpt}
        </div>
      )}
    </div>
  );
}
