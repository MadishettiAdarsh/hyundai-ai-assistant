# Deployment Guide (GitHub + Supabase + Render + Vercel)

This guide explains how to deploy **Hyundai AI Automotive Assistant – SmartDrive AI** to production using **Google Gemini Free Tier APIs**, **Supabase**, **Render**, and **Vercel**.

---

## Step 1: Obtain Required External API Keys
1. **Supabase**:
   - Create a project at [https://supabase.com](https://supabase.com).
   - Run all migrations in `supabase/migrations/` (see [SUPABASE_SETUP.md](./SUPABASE_SETUP.md)).
   - Collect `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_JWT_SECRET`.
2. **Google Gemini API (Free Tier Only)**:
   - Open [Google AI Studio](https://aistudio.google.com/apikey) and sign in with your Google account.
   - Click **Create API Key** (select or create a project **without** linking a paid Cloud Billing account to stay strictly on the Free Tier).
   - Copy your `GEMINI_API_KEY`.
   - Default Free-Tier Models:
     - Generation: `gemini-3.8-flash` (you can adjust `GEMINI_MODEL` if Google updates free-tier Flash model availability in AI Studio)
     - Embeddings: `gemini-embedding-001` with `GEMINI_EMBEDDING_DIMENSIONS=1536` (matching Supabase `vector(1536)`)
   - **Important Free-Tier Notice:** Free-tier RPM, TPM, and daily RPD quotas are controlled by Google AI Studio and can change over time. SmartDrive AI never enables paid billing or switches to paid fallback providers.

---

## Step 2: Push Source Code to GitHub
```bash
cd Hyundai-AI-Assistant
git init
git add .
git commit -m "Hyundai AI Automotive Assistant - SmartDrive AI (Google Gemini Free Tier)"
git branch -M main
git remote add origin https://github.com/<your-username>/hyundai-smartdrive-ai.git
git push -u origin main
```

---

## Step 3: Deploy Backend to Render
1. Sign in at [https://render.com](https://render.com) and click **New + → Blueprint** (or **New Web Service**).
2. Connect your GitHub repository. Render automatically reads `render.yaml` (`rootDir: backend`, `uvicorn main:app --host 0.0.0.0 --port $PORT`, `healthCheckPath: /health`).
3. Set the private environment variables in Render Dashboard:
   - `ENVIRONMENT=production`
   - `SUPABASE_URL=https://<your-project>.supabase.co`
   - `SUPABASE_ANON_KEY=<your-anon-key>`
   - `SUPABASE_SERVICE_ROLE_KEY=<your-service-role-key>`
   - `SUPABASE_JWT_SECRET=<your-jwt-secret>`
   - `SUPABASE_STORAGE_BUCKET=hyundai-brochures`
   - `GEMINI_API_KEY=<your-gemini-api-key>`
   - `GEMINI_MODEL=gemini-3.8-flash`
   - `GEMINI_EMBEDDING_MODEL=gemini-embedding-001`
   - `GEMINI_EMBEDDING_DIMENSIONS=1536`
   - `CORS_ORIGINS=https://<your-vercel-app>.vercel.app` (update immediately after Step 4)
4. Verify `GET https://<your-render-service>.onrender.com/health` returns `"status": "healthy"` and `"tier": "free-tier-only"`.

---

## Step 4: Deploy Frontend to Vercel
1. Sign in at [https://vercel.com](https://vercel.com) and click **Add New → Project**.
2. Import your GitHub repository and set **Root Directory** to `frontend`.
3. Framework Preset: **Vite** (`npm run build`, output directory `dist`). `frontend/vercel.json` handles React Router SPA rewrites.
4. Set Frontend Environment Variables in Vercel:
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`
   - `VITE_SUPABASE_URL=https://<your-project>.supabase.co`
   - `VITE_SUPABASE_ANON_KEY=<your-supabase-anon-key>`
   *(Never add `SUPABASE_SERVICE_ROLE_KEY` or `GEMINI_API_KEY` to Vercel!)*
5. Deploy, copy your live `https://<your-vercel-app>.vercel.app` URL, and:
   - Update `CORS_ORIGINS` on Render to `https://<your-vercel-app>.vercel.app`.
   - Update **Site URL** and **Redirect URLs** in Supabase Authentication Settings.

---

## Step 5: Re-Indexing Existing Documents (If Migrating From Another Embedding Model)
If your Supabase database previously held document chunks indexed with a different embedding model (e.g., an earlier provider), **never mix vector spaces**:
1. Authenticate as the user and call `POST /api/documents/reindex` with your Bearer JWT (or delete and re-upload older brochures).
2. This downloads each original PDF from Supabase Storage, re-chunks it, generates fresh 1536-dimensional `gemini-embedding-001` vectors, and replaces old vectors atomically per document.

---

## Step 6: Post-Deployment Verification Checklist
- [ ] Register a new account and sign in on the Vercel URL.
- [ ] Confirm `/settings` shows all 3 green checkmarks (`Supabase DB & Storage`, `Google Gemini API (Free Tier)`, `Gemini Embeddings (1536-dim)`).
- [ ] Upload Hyundai Alcazar, Creta, i20, and Aura PDF brochures.
- [ ] Verify documents reach `Processed` status and persist across reloads.
- [ ] Test RAG chat with source citations and page numbers.
- [ ] Test Model Comparison, Variant Comparison, and Recommendation workflows.
