-- Integration test for researcher-to-researcher isolation.
-- Run only against a disposable Supabase local/test database:
--   supabase test db
-- This test creates two synthetic auth users and rolls all changes back.
-- It does not use production credentials or real researcher/patient data.

create extension if not exists pgtap with schema extensions;

begin;

select plan(6);

-- Verify the target table has RLS enabled and forced.
select ok(
  (select relrowsecurity from pg_class where oid = 'public.research_sessions'::regclass),
  'research_sessions has row-level security enabled'
);
select ok(
  (select relforcerowsecurity from pg_class where oid = 'public.research_sessions'::regclass),
  'research_sessions forces row-level security'
);

-- Synthetic identities only. The migration trigger may create matching profiles.
insert into auth.users (id, instance_id, aud, role, email, encrypted_password, email_confirmed_at, created_at, updated_at)
values
  ('10000000-0000-4000-8000-000000000001', '00000000-0000-0000-0000-000000000000',
   'authenticated', 'authenticated', 'rls-user-a@example.invalid', crypt('test-only-password', gen_salt('bf')), now(), now(), now()),
  ('20000000-0000-4000-8000-000000000002', '00000000-0000-0000-0000-000000000000',
   'authenticated', 'authenticated', 'rls-user-b@example.invalid', crypt('test-only-password', gen_salt('bf')), now(), now(), now());

insert into public.research_sessions (
  id, owner_id, biomarker_branch, anatomical_site, illumination_condition
)
values
  ('30000000-0000-4000-8000-000000000003',
   '10000000-0000-4000-8000-000000000001',
   'hemoglobin', 'conjunctiva', 'unknown'),
  ('40000000-0000-4000-8000-000000000004',
   '20000000-0000-4000-8000-000000000002',
   'bilirubin', 'forehead', 'unknown');

set local role authenticated;

-- Simulate a signed-in request for user A.
select set_config('request.jwt.claim.sub', '10000000-0000-4000-8000-000000000001', true);
select set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-4000-8000-000000000001","role":"authenticated"}',
  true
);
select is(
  (select count(*)::integer from public.research_sessions),
  1,
  'user A sees exactly one research session'
);
select is(
  (select owner_id::text from public.research_sessions limit 1),
  '10000000-0000-4000-8000-000000000001',
  'user A cannot see user B research session'
);

-- Simulate a separate signed-in request for user B in the same transaction.
select set_config('request.jwt.claim.sub', '20000000-0000-4000-8000-000000000002', true);
select set_config(
  'request.jwt.claims',
  '{"sub":"20000000-0000-4000-8000-000000000002","role":"authenticated"}',
  true
);
select is(
  (select count(*)::integer from public.research_sessions),
  1,
  'user B sees exactly one research session'
);
select is(
  (select owner_id::text from public.research_sessions limit 1),
  '20000000-0000-4000-8000-000000000002',
  'user B cannot see user A research session'
);

select * from finish();
rollback;
