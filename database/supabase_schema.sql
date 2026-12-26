
-- =====================================
-- JobConnectAI Database
-- =====================================

-- 1. User Profiles
CREATE TABLE public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'candidate'
        CHECK (role IN ('candidate', 'recruiter', 'admin')),
    phone VARCHAR(20),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Jobs
CREATE TABLE public.jobs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    recruiter_id UUID NOT NULL REFERENCES public.profiles(id),
    title VARCHAR(200) NOT NULL,
    company VARCHAR(200) NOT NULL,
    location VARCHAR(200),
    job_type VARCHAR(50),
    description TEXT NOT NULL,
    requirements TEXT,
    salary_min NUMERIC(12,2),
    salary_max NUMERIC(12,2),
    status VARCHAR(20) DEFAULT 'draft'
        CHECK (status IN ('draft', 'published', 'closed')),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Applications
CREATE TABLE public.applications (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    job_id BIGINT NOT NULL REFERENCES public.jobs(id) ON DELETE CASCADE,
    candidate_id UUID NOT NULL REFERENCES public.profiles(id),
    cover_letter TEXT,
    status VARCHAR(30) DEFAULT 'pending'
        CHECK (status IN ('pending', 'reviewed', 'shortlisted', 'rejected', 'accepted')),
    applied_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(job_id, candidate_id)
);

-- 4. Resumes
CREATE TABLE public.resumes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    candidate_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    file_name VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    uploaded_at TIMESTAMPTZ DEFAULT NOW()
);

-- =====================================
-- Enable Row Level Security
-- =====================================

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.applications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.resumes ENABLE ROW LEVEL SECURITY;

-- Profiles: users can access their own profile
CREATE POLICY "Users view own profile"
ON public.profiles FOR SELECT
TO authenticated
USING (id = (SELECT auth.uid()));

CREATE POLICY "Users insert own profile"
ON public.profiles FOR INSERT
TO authenticated
WITH CHECK (id = (SELECT auth.uid()));

CREATE POLICY "Users update own profile"
ON public.profiles FOR UPDATE
TO authenticated
USING (id = (SELECT auth.uid()))
WITH CHECK (id = (SELECT auth.uid()));

-- Jobs: everyone can view published jobs
CREATE POLICY "Anyone view published jobs"
ON public.jobs FOR SELECT
TO anon, authenticated
USING (status = 'published');

CREATE POLICY "Recruiters create jobs"
ON public.jobs FOR INSERT
TO authenticated
WITH CHECK (
    recruiter_id = (SELECT auth.uid())
    AND EXISTS (
        SELECT 1 FROM public.profiles
        WHERE id = (SELECT auth.uid())
        AND role = 'recruiter'
    )
);

CREATE POLICY "Recruiters update own jobs"
ON public.jobs FOR UPDATE
TO authenticated
USING (recruiter_id = (SELECT auth.uid()))
WITH CHECK (recruiter_id = (SELECT auth.uid()));

CREATE POLICY "Recruiters delete own jobs"
ON public.jobs FOR DELETE
TO authenticated
USING (recruiter_id = (SELECT auth.uid()));

-- Applications: candidates view their applications
CREATE POLICY "Candidates view own applications"
ON public.applications FOR SELECT
TO authenticated
USING (candidate_id = (SELECT auth.uid()));

CREATE POLICY "Candidates submit applications"
ON public.applications FOR INSERT
TO authenticated
WITH CHECK (
    candidate_id = (SELECT auth.uid())
    AND EXISTS (
        SELECT 1 FROM public.jobs
        WHERE id = job_id AND status = 'published'
    )
);

-- Resumes: candidates manage their own resumes
CREATE POLICY "Candidates manage own resumes"
ON public.resumes FOR ALL
TO authenticated
USING (candidate_id = (SELECT auth.uid()))
WITH CHECK (candidate_id = (SELECT auth.uid()));
