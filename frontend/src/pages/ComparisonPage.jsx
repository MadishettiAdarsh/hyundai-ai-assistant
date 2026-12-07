import React, { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  GitCompareArrows,
  Loader2,
  AlertCircle,
  Sparkles,
  CheckCircle2,
  BookOpen,
} from 'lucide-react';
import { documentsApi, extractErrorMessage, vehiclesApi } from '../services/api';
import CitationBadge from '../components/CitationBadge';

const DEFAULT_MODELS = ['Hyundai Alcazar', 'Hyundai Creta', 'Hyundai i20', 'Hyundai Aura'];

export default function ComparisonPage() {
  const [availableModels, setAvailableModels] = useState(DEFAULT_MODELS);
  const [comparisonType, setComparisonType] = useState('models');
  const [vehicleA, setVehicleA] = useState('Hyundai Alcazar');
  const [vehicleB, setVehicleB] = useState('Hyundai Creta');
  const [variantA, setVariantA] = useState('Prestige');
  const [variantB, setVariantB] = useState('Signature');
  const [highlightDiffsOnly, setHighlightDiffsOnly] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  useEffect(() => {
    documentsApi
      .list({ status: 'completed' })
      .then((res) => {
        if (res.available_models && res.available_models.length > 0) {
          setAvailableModels(res.available_models);
          if (!res.available_models.includes(vehicleA)) {
            setVehicleA(res.available_models[0]);
          }
          if (res.available_models.length > 1 && !res.available_models.includes(vehicleB)) {
            setVehicleB(res.available_models[1]);
          }
        }
      })
      .catch(() => {});
  }, []);

  const runComparison = async (payload) => {
    setLoading(true);
    setError('');
    try {
      const res = await vehiclesApi.compare(payload);
      setResult(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'Comparison failed.'));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    runComparison({
      comparison_type: comparisonType,
      vehicle_a: vehicleA,
      vehicle_b: comparisonType === 'variants' ? vehicleA : vehicleB,
      variant_a: comparisonType === 'variants' ? variantA : null,
      variant_b: comparisonType === 'variants' ? variantB : null,
    });
  };

  const applyPreset = (preset) => {
    setComparisonType(preset.type);
    setVehicleA(preset.a);
    setVehicleB(preset.b);
    if (preset.varA) setVariantA(preset.varA);
    if (preset.varB) setVariantB(preset.varB);
    runComparison({
      comparison_type: preset.type,
      vehicle_a: preset.a,
      vehicle_b: preset.b,
      variant_a: preset.varA || null,
      variant_b: preset.varB || null,
    });
  };

  const visibleRows =
    result?.rows?.filter((row) => (!highlightDiffsOnly ? true : row.is_different)) || [];

  const renderCellValue = (val) => {
    const isUnavailable =
      !val || val.toLowerCase().includes('not available in uploaded documents');
    if (isUnavailable) {
      return (
        <span className="inline-block px-2 py-0.5 rounded bg-slate-800 text-slate-400 text-xs italic">
          Not available in uploaded documents.
        </span>
      );
    }
    return <span className="text-slate-100">{val}</span>;
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">
          Vehicle & Variant Comparison
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Compare Hyundai models or variants side-by-side grounded strictly in uploaded brochure evidence.
        </p>
      </div>

      {/* Assessment Quick Presets */}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() =>
            applyPreset({ type: 'models', a: 'Hyundai Alcazar', b: 'Hyundai Creta' })
          }
          className="px-3 py-1.5 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-700 text-xs font-medium text-slate-200 flex items-center gap-1.5"
        >
          <Sparkles className="w-3.5 h-3.5 text-hyundai-red" />
          Alcazar vs Creta
        </button>
        <button
          type="button"
          onClick={() => applyPreset({ type: 'models', a: 'Hyundai i20', b: 'Hyundai Aura' })}
          className="px-3 py-1.5 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-700 text-xs font-medium text-slate-200 flex items-center gap-1.5"
        >
          <Sparkles className="w-3.5 h-3.5 text-hyundai-red" />
          i20 vs Aura
        </button>
        <button
          type="button"
          onClick={() =>
            applyPreset({
              type: 'variants',
              a: 'Hyundai Alcazar',
              b: 'Hyundai Alcazar',
              varA: 'Prestige',
              varB: 'Signature',
            })
          }
          className="px-3 py-1.5 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-700 text-xs font-medium text-slate-200 flex items-center gap-1.5"
        >
          <Sparkles className="w-3.5 h-3.5 text-blue-400" />
          Alcazar Variants (Prestige vs Signature)
        </button>
      </div>

      {/* Comparison Controls */}
      <form
        onSubmit={handleSubmit}
        className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6 space-y-5"
      >
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => setComparisonType('models')}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              comparisonType === 'models'
                ? 'bg-hyundai-red text-white border-hyundai-red'
                : 'bg-navy-950 text-slate-300 border-navy-700 hover:border-slate-500'
            }`}
          >
            Compare Two Models
          </button>
          <button
            type="button"
            onClick={() => setComparisonType('variants')}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              comparisonType === 'variants'
                ? 'bg-hyundai-red text-white border-hyundai-red'
                : 'bg-navy-950 text-slate-300 border-navy-700 hover:border-slate-500'
            }`}
          >
            Compare Variants
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 items-end">
          {comparisonType === 'models' ? (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Vehicle Model A
                </label>
                <input
                  list="hyundai-models-list"
                  value={vehicleA}
                  onChange={(e) => setVehicleA(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Vehicle Model B
                </label>
                <input
                  list="hyundai-models-list"
                  value={vehicleB}
                  onChange={(e) => setVehicleB(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
                  required
                />
              </div>
            </>
          ) : (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Vehicle Model
                </label>
                <input
                  list="hyundai-models-list"
                  value={vehicleA}
                  onChange={(e) => setVehicleA(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
                  required
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Variant A
                  </label>
                  <input
                    type="text"
                    value={variantA}
                    onChange={(e) => setVariantA(e.target.value)}
                    placeholder="e.g. Prestige"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Variant B
                  </label>
                  <input
                    type="text"
                    value={variantB}
                    onChange={(e) => setVariantB(e.target.value)}
                    placeholder="e.g. Signature"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
                    required
                  />
                </div>
              </div>
            </>
          )}

          <datalist id="hyundai-models-list">
            {Array.from(new Set([...availableModels, ...DEFAULT_MODELS])).map((m) => (
              <option key={m} value={m} />
            ))}
          </datalist>

          <button
            type="submit"
            disabled={loading}
            className="py-2.5 px-5 rounded-xl bg-hyundai-red hover:bg-hyundai-redHover disabled:opacity-50 text-white text-sm font-semibold flex items-center justify-center gap-2 transition-colors"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Comparing Brochures...
              </>
            ) : (
              <>
                <GitCompareArrows className="w-4 h-4" />
                Compare Now
              </>
            )}
          </button>
        </div>
      </form>

      {error && (
        <div className="p-4 rounded-xl bg-red-500/15 border border-red-500/30 text-red-200 text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-6">
          {/* Executive Summary */}
          <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
              <h2 className="text-lg font-bold text-white">
                {result.label_a} <span className="text-hyundai-red">vs</span> {result.label_b}
              </h2>
              <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={highlightDiffsOnly}
                  onChange={(e) => setHighlightDiffsOnly(e.target.checked)}
                  className="rounded border-navy-600 bg-navy-950 text-hyundai-red focus:ring-hyundai-red"
                />
                Show Differences Only
              </label>
            </div>
            <div className="ai-markdown text-sm">
              <ReactMarkdown>{result.summary}</ReactMarkdown>
            </div>
          </div>

          {/* Variant Details Grid */}
          {result.variant_details && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-5">
                <h3 className="text-sm font-semibold text-emerald-300 mb-3 flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4" />
                  Common Features
                </h3>
                <ul className="space-y-1.5 text-xs text-slate-200 list-disc pl-4">
                  {(result.variant_details.common_features || []).length === 0 ? (
                    <li className="text-slate-400">Not available in uploaded documents.</li>
                  ) : (
                    result.variant_details.common_features.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))
                  )}
                </ul>
              </div>

              <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-5">
                <h3 className="text-sm font-semibold text-blue-300 mb-3">
                  Unique to {result.label_a}
                </h3>
                <ul className="space-y-1.5 text-xs text-slate-200 list-disc pl-4">
                  {(result.variant_details.unique_to_a || []).length === 0 ? (
                    <li className="text-slate-400">Not available in uploaded documents.</li>
                  ) : (
                    result.variant_details.unique_to_a.map((item, i) => <li key={i}>{item}</li>)
                  )}
                </ul>
              </div>

              <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-5">
                <h3 className="text-sm font-semibold text-hyundai-red mb-3">
                  Unique to {result.label_b}
                </h3>
                <ul className="space-y-1.5 text-xs text-slate-200 list-disc pl-4">
                  {(result.variant_details.unique_to_b || []).length === 0 ? (
                    <li className="text-slate-400">Not available in uploaded documents.</li>
                  ) : (
                    result.variant_details.unique_to_b.map((item, i) => <li key={i}>{item}</li>)
                  )}
                </ul>
              </div>
            </div>
          )}

          {/* Comparison Table */}
          {visibleRows.length > 0 && (
            <div className="bg-navy-900 border border-navy-700/80 rounded-2xl overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-navy-950/70 border-b border-navy-700/80 text-xs uppercase tracking-wider text-slate-400">
                      <th className="py-3.5 px-4 font-semibold">Category</th>
                      <th className="py-3.5 px-4 font-semibold">Specification</th>
                      <th className="py-3.5 px-4 font-semibold text-blue-300">{result.label_a}</th>
                      <th className="py-3.5 px-4 font-semibold text-hyundai-red">
                        {result.label_b}
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-navy-800 text-sm">
                    {visibleRows.map((row, idx) => (
                      <tr
                        key={idx}
                        className={
                          row.is_different
                            ? 'bg-hyundai-red/[0.04] hover:bg-navy-800/60'
                            : 'hover:bg-navy-800/40'
                        }
                      >
                        <td className="py-3 px-4 text-xs font-semibold text-slate-400 align-top">
                          {row.category}
                        </td>
                        <td className="py-3 px-4 font-medium text-white align-top">
                          <div className="flex items-center gap-2">
                            <span>{row.specification}</span>
                            {row.is_different && (
                              <span className="px-1.5 py-0.5 rounded bg-hyundai-red/20 text-hyundai-red text-[10px] font-semibold">
                                DIFF
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="py-3 px-4 text-xs leading-relaxed align-top">
                          {renderCellValue(row.vehicle_a_value)}
                        </td>
                        <td className="py-3 px-4 text-xs leading-relaxed align-top">
                          {renderCellValue(row.vehicle_b_value)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Citations */}
          {result.citations && result.citations.length > 0 && (
            <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6 space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-blue-400" />
                Supporting Brochure Citations ({result.citations.length})
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                {result.citations.slice(0, 10).map((c, idx) => (
                  <CitationBadge key={`${c.document_id}-${c.chunk_number}-${idx}`} citation={c} index={idx} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
