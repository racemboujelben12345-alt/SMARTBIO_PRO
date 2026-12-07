-- SMARTBIO PRO: Initial Supabase schema & Row Level Security (RLS)
-- Separates user profile information from research capture metadata.
-- Raw research images and patient identifiers MUST NEVER be stored in this database.

create extension if not exists pgcrypto;

-- 1. User profiles (account/researcher metadata only)
create table if not exists public.user_profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null,
  full_name text not null default '',
  organization text not null default '',
  role text not null default '',
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now()),
  constraint user_profiles_full_name_len check (char_length(full_name) <= 120),
  constraint user_profiles_org_len check (char_length(organization) <= 120),
  constraint user_profiles_role_len check (char_length(role) <= 80)
);

alter table public.user_profiles enable row level security;
alter table public.user_profiles force row level security;

drop policy if exists "Users can view their own profile" on public.user_profiles;
create policy "Users can view their own profile"
  on public.user_profiles
  for select
  to authenticated
  using (auth.uid() = id);

drop policy if exists "Users can insert their own profile" on public.user_profiles;
create policy "Users can insert their own profile"
  on public.user_profiles
  for insert
  to authenticated
  with check (auth.uid() = id);

drop policy if exists "Users can update their own profile" on public.user_profiles;
create policy "Users can update their own profile"
  on public.user_profiles
  for update
  to authenticated
  using (auth.uid() = id)
  with check (auth.uid() = id);

drop policy if exists "Users can delete their own profile" on public.user_profiles;
create policy "Users can delete their own profile"
  on public.user_profiles
  for delete
  to authenticated
  using (auth.uid() = id);

-- 2. Research capture sessions (acquisition metadata only; no images, no patient PII)
create table if not exists public.research_sessions (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  biomarker_branch text not null,
  anatomical_site text not null,
  illumination_condition text not null,
  device_platform text not null default 'unknown',
  local_image_captured boolean not null default false,
  notes text not null default '',
  quality_status text not null default 'not_assessed',
  analysis_status text not null default 'unavailable',
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now()),
  constraint research_sessions_branch_check check (
    biomarker_branch in ('hemoglobin', 'bilirubin')
  ),
  constraint research_sessions_roi_contract_check check (
    (biomarker_branch = 'hemoglobin' and anatomical_site in ('conjunctiva', 'nailbed'))
    or
    (biomarker_branch = 'bilirubin' and anatomical_site in ('forehead', 'sternum', 'abdomen'))
  ),
  constraint research_sessions_illumination_check check (
    illumination_condition in ('ambient_controlled', 'flash_off', 'flash_on', 'unknown')
  ),
  constraint research_sessions_platform_check check (
    device_platform in ('android', 'ios', 'web', 'unknown')
  ),
  constraint research_sessions_quality_check check (
    quality_status in ('not_assessed', 'pending_review')
  ),
  constraint research_sessions_analysis_check check (
    analysis_status in ('unavailable', 'pending_python_pipeline')
  ),
  constraint research_sessions_notes_len check (char_length(notes) <= 500)
);

create index if not exists research_sessions_owner_created_idx
  on public.research_sessions (owner_id, created_at desc);

alter table public.research_sessions enable row level security;
alter table public.research_sessions force row level security;

drop policy if exists "Researchers can view their own sessions" on public.research_sessions;
create policy "Researchers can view their own sessions"
  on public.research_sessions
  for select
  to authenticated
  using (auth.uid() = owner_id);

drop policy if exists "Researchers can insert their own sessions" on public.research_sessions;
create policy "Researchers can insert their own sessions"
  on public.research_sessions
  for insert
  to authenticated
  with check (auth.uid() = owner_id);

drop policy if exists "Researchers can update their own sessions" on public.research_sessions;
create policy "Researchers can update their own sessions"
  on public.research_sessions
  for update
  to authenticated
  using (auth.uid() = owner_id)
  with check (auth.uid() = owner_id);

drop policy if exists "Researchers can delete their own sessions" on public.research_sessions;
create policy "Researchers can delete their own sessions"
  on public.research_sessions
  for delete
  to authenticated
  using (auth.uid() = owner_id);

-- 3. Automatic updated_at maintenance
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = timezone('utc', now());
  return new;
end;
$$;

drop trigger if exists user_profiles_set_updated_at on public.user_profiles;
create trigger user_profiles_set_updated_at
  before update on public.user_profiles
  for each row
  execute function public.set_updated_at();

drop trigger if exists research_sessions_set_updated_at on public.research_sessions;
create trigger research_sessions_set_updated_at
  before update on public.research_sessions
  for each row
  execute function public.set_updated_at();

-- 4. Provision minimal profile row on new user registration
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.user_profiles (id, email, full_name, organization, role)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(new.raw_user_meta_data ->> 'full_name', new.raw_user_meta_data ->> 'name', ''),
    coalesce(new.raw_user_meta_data ->> 'organization', ''),
    coalesce(new.raw_user_meta_data ->> 'role', '')
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row
  execute function public.handle_new_user();
