import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  Compass,
  Loader2,
  AlertCircle,
  CheckCircle2,
  AlertTriangle,
  CarFront,
  BookOpen,
  Info,
} from 'lucide-react';
import { extractErrorMessage, vehiclesApi } from '../services/api';
import CitationBadge from '../components/CitationBadge';

const COMFORT_OPTIONS = [
  'Ventilated Seats',
  'Panoramic Sunroof',
  'Rear AC Vents',
  'Captain Seats',
  'Dual-Zone Climate Control',
  'Spacious Boot',
];

const SAFETY_OPTIONS = [
  '6 Airbags',
  'ADAS / Forward Collision Avoidance',
  '360-Degree Camera',
  'Electronic Stability Control (ESC)',
  'ISOFIX Child Mounts',
  'TPMS',
];

const TECH_OPTIONS = [
  'Large Touchscreen Infotainment',
  'Digital Instrument Cluster',
  'Wireless Charging',
  'Connected Car / Bluelink',
  'Bose / Premium Audio',
  'Apple CarPlay & Android Auto',
];

export default function RecommendationPage() {
  const [form, setForm] = useState({
    budget: '',
    family_members: 5,
    seating_requirement: '6/7-seater',
    daily_driving: '35 km mixed city commute',
    highway_usage: 'Frequent weekend family highway trips',
    comfort_priorities: ['Ventilated Seats', 'Panoramic Sunroof', 'Rear AC Vents'],
    safety_priorities: ['6 Airbags', 'ADAS / Forward Collision Avoidance', 'Electronic Stability Control (ESC)'],
    technology_preferences: ['Connected Car / Bluelink', 'Large Touchscreen Infotainment'],
    performance_expectations: 'Strong highway overtaking & smooth automatic',
    additional_notes: '',
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const toggleMulti = (field, value) => {
    setForm((prev) => {
      const exists = prev[field].includes(value);
      return {
        ...prev,
        [field]: exists
          ? prev[field].filter((v) => v !== value)
          : [...prev[field], value],
      };
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const res = await vehiclesApi.recommend({
        ...form,
        family_members: Number(form.family_members) || 4,
      });
      setResult(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to generate vehicle recommendation.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">
          Personalized Vehicle Recommendation
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Enter customer priorities to receive an evidence-based Hyundai recommendation backed by uploaded brochure vectors.
        </p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Form Panel */}
        <form
          onSubmit={handleSubmit}
          className="xl:col-span-5 bg-navy-900 border border-navy-700/80 rounded-2xl p-6 space-y-4"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Budget Range
              </label>
              <input
                type="text"
                value={form.budget}
                onChange={(e) => setForm({ ...form, budget: e.target.value })}
                placeholder="e.g., 15-22 Lakhs (optional)"
                className="w-full px-3.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-hyundai-red"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Family Members
              </label>
              <input
                type="number"
                min={1}
                max={12}
                value={form.family_members}
                onChange={(e) => setForm({ ...form, family_members: e.target.value })}
                className="w-full px-3.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Seating Requirement
            </label>
            <select
              value={form.seating_requirement}
              onChange={(e) => setForm({ ...form, seating_requirement: e.target.value })}
              className="w-full px-3.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
            >
              <option value="5-seater">5-seater (Compact / Mid-size)</option>
              <option value="6-seater (Captain seats)">6-seater (Captain seats)</option>
              <option value="7-seater">7-seater (3-row family SUV)</option>
              <option value="6/7-seater">Flexible 6 or 7-seater</option>
            </select>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Daily Driving Requirements
              </label>
              <input
                type="text"
                value={form.daily_driving}
                onChange={(e) => setForm({ ...form, daily_driving: e.target.value })}
                className="w-full px-3.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Highway Usage
              </label>
              <input
                type="text"
                value={form.highway_usage}
                onChange={(e) => setForm({ ...form, highway_usage: e.target.value })}
                className="w-full px-3.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Performance Expectations
            </label>
            <input
              type="text"
              value={form.performance_expectations}
              onChange={(e) => setForm({ ...form, performance_expectations: e.target.value })}
              className="w-full px-3.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
            />
          </div>

          {/* Multi-select Chips */}
          {[
            { label: 'Comfort Priorities', field: 'comfort_priorities', options: COMFORT_OPTIONS },
            { label: 'Safety Priorities', field: 'safety_priorities', options: SAFETY_OPTIONS },
            { label: 'Technology Preferences', field: 'technology_preferences', options: TECH_OPTIONS },
          ].map((group) => (
            <div key={group.field}>
              <label className="block text-xs font-medium text-slate-300 mb-2">
                {group.label}
              </label>
              <div className="flex flex-wrap gap-1.5">
                {group.options.map((opt) => {
                  const selected = form[group.field].includes(opt);
                  return (
                    <button
                      key={opt}
                      type="button"
                      onClick={() => toggleMulti(group.field, opt)}
                      className={`px-2.5 py-1 rounded-lg text-xs border transition-colors ${
                        selected
                          ? 'bg-hyundai-red/20 border-hyundai-red text-white font-medium'
                          : 'bg-navy-950 border-navy-700 text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {opt}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Additional Customer Notes
            </label>
            <textarea
              rows={2}
              value={form.additional_notes}
              onChange={(e) => setForm({ ...form, additional_notes: e.target.value })}
              placeholder="Any specific transmission, fuel type, or boot space needs..."
              className="w-full px-3.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-hyundai-red"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 px-4 rounded-xl bg-hyundai-red hover:bg-hyundai-redHover disabled:opacity-50 text-white text-sm font-semibold flex items-center justify-center gap-2 transition-colors shadow-lg shadow-hyundai-red/20"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Analyzing Brochures...
              </>
            ) : (
              <>
                <Compass className="w-4 h-4" />
                Generate Recommendation
              </>
            )}
          </button>
        </form>

        {/* Recommendation Result Panel */}
        <div className="xl:col-span-7 space-y-5">
          {error && (
            <div className="p-4 rounded-xl bg-red-500/15 border border-red-500/30 text-red-200 text-sm flex items-center gap-2">
              <AlertCircle className="w-5 h-5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {!result && !loading && (
            <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-10 text-center text-slate-400">
              <CarFront className="w-12 h-12 mx-auto mb-3 text-slate-600" />
              <p className="text-base font-semibold text-slate-200">
                Ready to Evaluate Customer Requirements
              </p>
              <p className="text-xs mt-1.5 max-w-md mx-auto">
                Fill in the customer profile on the left and click Generate Recommendation. SmartDrive AI searches across all your uploaded Hyundai brochures without inventing prices or unverified specs.
              </p>
            </div>
          )}

          {loading && (
            <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-12 flex flex-col items-center gap-3 text-slate-300">
              <Loader2 className="w-8 h-8 animate-spin text-hyundai-red" />
              <p className="text-sm font-medium">
                Evaluating uploaded Hyundai brochures against customer profile...
              </p>
            </div>
          )}

          {result && !loading && (
            <div className="space-y-5">
              {/* Hero Match */}
              <div className="bg-gradient-to-br from-navy-800 to-navy-900 border border-hyundai-red/40 rounded-2xl p-6">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-hyundai-red">
                  Recommended Hyundai Vehicle
                </span>
                <div className="flex flex-wrap items-baseline justify-between gap-2 mt-1">
                  <h2 className="text-2xl font-bold text-white">{result.recommended_vehicle}</h2>
                  {result.alternative_vehicle && (
                    <span className="text-xs px-3 py-1 rounded-full bg-navy-950 border border-navy-700 text-slate-300">
                      Alternative: <strong className="text-white">{result.alternative_vehicle}</strong>
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-400 mt-3 pt-3 border-t border-navy-700/70">
                  <strong className="text-slate-200">Requirement Summary:</strong>{' '}
                  {result.customer_requirement_summary}
                </p>
              </div>

              {/* Rationale */}
              {result.detailed_rationale && (
                <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6">
                  <h3 className="text-sm font-semibold text-white mb-2">Consultant Rationale</h3>
                  <div className="ai-markdown text-sm">
                    <ReactMarkdown>{result.detailed_rationale}</ReactMarkdown>
                  </div>
                </div>
              )}

              {/* Evidence, Advantages, Limitations */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-5">
                  <h3 className="text-sm font-semibold text-emerald-300 mb-3 flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4" />
                    Advantages & Fit
                  </h3>
                  <ul className="space-y-2 text-xs text-slate-200 list-disc pl-4">
                    {(result.advantages || []).length === 0 ? (
                      <li className="text-slate-400">See rationale above.</li>
                    ) : (
                      result.advantages.map((a, i) => <li key={i}>{a}</li>)
                    )}
                  </ul>
                </div>

                <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-5">
                  <h3 className="text-sm font-semibold text-amber-300 mb-3 flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4" />
                    Limitations & Trade-offs
                  </h3>
                  <ul className="space-y-2 text-xs text-slate-200 list-disc pl-4">
                    {(result.limitations || []).length === 0 ? (
                      <li className="text-slate-400">No major documented limitations noted.</li>
                    ) : (
                      result.limitations.map((l, i) => <li key={i}>{l}</li>)
                    )}
                  </ul>
                </div>
              </div>

              {/* Supporting Evidence */}
              {result.supporting_evidence && result.supporting_evidence.length > 0 && (
                <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-5">
                  <h3 className="text-sm font-semibold text-blue-300 mb-3">Supporting Brochure Evidence</h3>
                  <ul className="space-y-1.5 text-xs text-slate-200 list-disc pl-4">
                    {result.supporting_evidence.map((ev, i) => (
                      <li key={i}>{ev}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Unavailable Info */}
              {result.unavailable_information && result.unavailable_information.length > 0 && (
                <div className="bg-amber-500/10 border border-amber-500/30 rounded-2xl p-4 text-xs text-amber-200">
                  <div className="font-semibold flex items-center gap-1.5 mb-1.5">
                    <Info className="w-4 h-4" />
                    Information Not Available in Uploaded Brochures
                  </div>
                  <ul className="list-disc pl-5 space-y-1">
                    {result.unavailable_information.map((u, i) => (
                      <li key={i}>{u}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Source Citations */}
              {result.citations && result.citations.length > 0 && (
                <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-5 space-y-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
                    <BookOpen className="w-4 h-4 text-blue-400" />
                    Source References ({result.citations.length})
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                    {result.citations.slice(0, 8).map((c, idx) => (
                      <CitationBadge
                        key={`${c.document_id}-${c.chunk_number}-${idx}`}
                        citation={c}
                        index={idx}
                      />
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
