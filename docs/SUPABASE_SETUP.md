# Supabase Database, pgvector, Auth & Storage Setup

Follow these steps to configure your Supabase project for **Hyundai AI Automotive Assistant – SmartDrive AI**.

## 1. Create a Supabase Project
1. Sign in at [https://supabase.com](https://supabase.com) and create a new project.
2. Save your database password securely.
3. Navigate to **Project Settings → API** and note:
   - **Project URL** (`SUPABASE_URL` / `VITE_SUPABASE_URL`)
   - **anon / public key** (`SUPABASE_ANON_KEY` / `VITE_SUPABASE_ANON_KEY`)
   - **service_role key** (`SUPABASE_SERVICE_ROLE_KEY` — **backend only, NEVER expose on frontend**)
   - **JWT Secret** (`SUPABASE_JWT_SECRET` — under Project Settings → API → JWT Settings, backend only)

## 2. Run SQL Migrations in Order
Open **SQL Editor** in your Supabase Dashboard and execute the three migration files sequentially:

1. `supabase/migrations/001_initial_schema.sql`
   - Enables `pgcrypto` and `vector` (`pgvector`) extensions.
   - Creates `profiles`, `documents`, `document_chunks` (`vector(1536)` with HNSW cosine index), `conversations`, and `chat_messages`.
   - Configures triggers to auto-create user profiles on signup and maintain `updated_at` timestamps.

2. `supabase/migrations/002_rls_and_storage.sql`
   - Enables Row Level Security (RLS) on all 5 tables.
   - Enforces user-scoped `SELECT`, `INSERT`, `UPDATE`, and `DELETE` policies using `auth.uid()`.
   - Creates the private `hyundai-brochures` Storage bucket (50 MB limit, `application/pdf` only) and per-user folder policies.

3. `supabase/migrations/003_vector_search_functions.sql`
   - Creates `match_document_chunks(...)` RPC for pgvector cosine similarity search (`1 - (embedding <=> query_embedding)`), filtered by `user_id`, `vehicle_model`, `document_id`, `completed` status, and similarity threshold.
   - Creates `get_user_vehicle_models(...)` helper RPC.

## 3. Configure Authentication URLs
1. Go to **Authentication → URL Configuration**.
2. Set **Site URL** to your deployed Vercel frontend URL (e.g., `https://smartdrive-ai.vercel.app`) or `http://localhost:5173` for local testing.
3. Add both local and production URLs under **Redirect URLs**:
   - `http://localhost:5173/**`
   - `https://your-vercel-app.vercel.app/**`
4. Under **Authentication → Providers → Email**, ensure Email provider is enabled. (For rapid testing, you may optionally toggle off "Confirm email" in Supabase Auth settings, or confirm emails via inbox).
