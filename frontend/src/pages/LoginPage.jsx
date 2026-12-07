import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { CarFront, Eye, EyeOff, Loader2, ShieldCheck, AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { signIn, isConfigured } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || '/';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!email.trim() || !password) {
      setError('Please enter both your email address and password.');
      return;
    }
    setSubmitting(true);
    try {
      await signIn(email.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(err.message || 'Invalid email or password.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-navy-950 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-2 bg-navy-900 border border-navy-700/80 rounded-2xl overflow-hidden shadow-2xl">
        {/* Left Branding Panel */}
        <div className="hidden md:flex flex-col justify-between p-8 bg-gradient-to-br from-navy-800 via-navy-900 to-navy-950 border-r border-navy-700/70">
          <div>
            <div className="flex items-center gap-3 mb-8">
              <div className="w-11 h-11 rounded-xl bg-hyundai-red flex items-center justify-center shadow-lg shadow-hyundai-red/25">
                <CarFront className="w-6 h-6 text-white" />
              </div>
              <div>
                <span className="text-lg font-bold text-white tracking-tight">
                  SmartDrive <span className="text-hyundai-red">AI</span>
                </span>
                <p className="text-xs text-slate-400">Hyundai Automotive Intelligence</p>
              </div>
            </div>
            <h2 className="text-2xl font-bold text-white leading-snug mb-3">
              Evidence-Based Hyundai Vehicle Consulting
            </h2>
            <p className="text-sm text-slate-300 leading-relaxed">
              Upload official Hyundai brochures, explore verified model features, compare variants side-by-side, and generate tailored customer recommendations with exact page citations.
            </p>
          </div>
          <div className="space-y-3 pt-6 border-t border-navy-700/60">
            <div className="flex items-center gap-2.5 text-xs text-slate-300">
              <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
              <span>Zero hallucination policy with page-level brochure citations</span>
            </div>
            <div className="flex items-center gap-2.5 text-xs text-slate-300">
              <ShieldCheck className="w-4 h-4 text-blue-400 shrink-0" />
              <span>Protected by Supabase Auth & PostgreSQL Row Level Security</span>
            </div>
          </div>
        </div>

        {/* Right Login Form */}
        <div className="p-6 sm:p-8 flex flex-col justify-center">
          <div className="md:hidden flex items-center gap-2.5 mb-6">
            <div className="w-9 h-9 rounded-lg bg-hyundai-red flex items-center justify-center">
              <CarFront className="w-5 h-5 text-white" />
            </div>
            <span className="text-base font-bold text-white">
              SmartDrive <span className="text-hyundai-red">AI</span>
            </span>
          </div>

          <h1 className="text-2xl font-bold text-white mb-1">Welcome Back</h1>
          <p className="text-sm text-slate-400 mb-6">
            Sign in to access your Hyundai brochure knowledge base
          </p>

          {!isConfigured && (
            <div className="mb-4 p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>
                Supabase environment variables are not set in <code>frontend/.env</code>. Configure{' '}
                <code>VITE_SUPABASE_URL</code> and <code>VITE_SUPABASE_ANON_KEY</code> to enable authentication.
              </span>
            </div>
          )}

          {error && (
            <div className="mb-4 p-3 rounded-xl bg-red-500/15 border border-red-500/30 text-red-200 text-xs flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Email Address
              </label>
              <input
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="consultant@cyepro.com"
                className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-hyundai-red transition-colors"
                required
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Password
              </label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-3.5 py-2.5 pr-10 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-hyundai-red transition-colors"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200"
                  aria-label="Toggle password visibility"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-4 rounded-xl bg-hyundai-red hover:bg-hyundai-redHover disabled:opacity-60 text-white font-semibold text-sm flex items-center justify-center gap-2 transition-colors shadow-lg shadow-hyundai-red/20"
            >
              {submitting ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Signing In...
                </>
              ) : (
                'Sign In'
              )}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-400">
            Don&apos;t have an account?{' '}
            <Link to="/register" className="text-hyundai-red hover:underline font-semibold">
              Create Consultant Account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
