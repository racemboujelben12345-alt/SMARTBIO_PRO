-- Integration test for researcher profile isolation.
-- Run only against a disposable Supabase local/test database:
--   supabase test db
-- Uses synthetic auth identities and rolls all changes back.
-- No production credentials, real researcher data, or patient data are used.

create extension if not exists pgtap with schema extensions;

begin;

select plan(16);

select ok(
  (select relrowsecurity from pg_class where oid = 'public.user_profiles'::regclass),
  'user_profiles has row-level security enabled'
);
select ok(
  (select relforcerowsecurity from pg_class where oid = 'public.user_profiles'::regclass),
  'user_profiles forces row-level security'
);

-- The auth trigger provisions profiles for these synthetic users.
insert into auth.users (id, instance_id, aud, role, email, encrypted_password, email_confirmed_at, created_at, updated_at)
values
  ('71000000-0000-4000-8000-000000000001', '00000000-0000-0000-0000-000000000000',
   'authenticated', 'authenticated', 'profile-user-a@example.invalid', crypt('test-only-password', gen_salt('bf')), now(), now(), now()),
  ('72000000-0000-4000-8000-000000000002', '00000000-0000-0000-0000-000000000000',
   'authenticated', 'authenticated', 'profile-user-b@example.invalid', crypt('test-only-password', gen_salt('bf')), now(), now(), now()),
  ('73000000-0000-4000-8000-000000000003', '00000000-0000-0000-0000-000000000000',
   'authenticated', 'authenticated', 'profile-user-c@example.invalid', crypt('test-only-password', gen_salt('bf')), now(), now(), now());

-- Keep user C as a valid auth identity but remove its profile so INSERT policy
-- behavior can be tested independently from the auth.users provisioning trigger.
delete from public.user_profiles
where id = '73000000-0000-4000-8000-000000000003';

set local role authenticated;

-- Simulate an authenticated request for user A.
select set_config('request.jwt.claim.sub', '71000000-0000-4000-8000-000000000001', true);
select set_config(
  'request.jwt.claims',
  '{"sub":"71000000-0000-4000-8000-000000000001","role":"authenticated"}',
  true
);
select is(
  (select count(*)::integer from public.user_profiles),
  1,
  'user A sees exactly one profile'
);
select is(
  (select id::text from public.user_profiles limit 1),
  '71000000-0000-4000-8000-000000000001',
  'user A cannot read user B profile'
);

update public.user_profiles
set full_name = 'Profile A updated'
where id = '71000000-0000-4000-8000-000000000001';
select is(
  (select full_name from public.user_profiles
   where id = '71000000-0000-4000-8000-000000000001'),
  'Profile A updated',
  'user A can update their own profile'
);

with updated as (
  update public.user_profiles
  set full_name = 'unauthorized change'
  where id = '72000000-0000-4000-8000-000000000002'
  returning id
)
select is(
  (select count(*)::integer from updated),
  0,
  'user A cannot update user B profile'
);

select throws_ok(
  $$
    update public.user_profiles
    set id = '72000000-0000-4000-8000-000000000002'
    where id = '71000000-0000-4000-8000-000000000001'
  $$,
  '42501',
  'new row violates row-level security policy for table "user_profiles"',
  'user A cannot transfer profile ownership to user B'
);

select throws_ok(
  $$
    insert into public.user_profiles (id, email, full_name, organization, role)
    values (
      '73000000-0000-4000-8000-000000000003',
      'profile-user-c@example.invalid',
      'Unauthorized profile',
      '',
      ''
    )
  $$,
  '42501',
  'new row violates row-level security policy for table "user_profiles"',
  'user A cannot insert a profile for user C'
);

with deleted as (
  delete from public.user_profiles
  where id = '72000000-0000-4000-8000-000000000002'
  returning id
)
select is(
  (select count(*)::integer from deleted),
  0,
  'user A cannot delete user B profile'
);

with deleted as (
  delete from public.user_profiles
  where id = '71000000-0000-4000-8000-000000000001'
  returning id
)
select is(
  (select count(*)::integer from deleted),
  1,
  'user A can delete their own profile'
);

-- Simulate a separate authenticated request for user B.
select set_config('request.jwt.claim.sub', '72000000-0000-4000-8000-000000000002', true);
select set_config(
  'request.jwt.claims',
  '{"sub":"72000000-0000-4000-8000-000000000002","role":"authenticated"}',
  true
);
select is(
  (select count(*)::integer from public.user_profiles),
  1,
  'user B sees exactly one profile'
);
select is(
  (select id::text from public.user_profiles limit 1),
  '72000000-0000-4000-8000-000000000002',
  'user B cannot read user A profile'
);

update public.user_profiles
set organization = 'Research Unit B'
where id = '72000000-0000-4000-8000-000000000002';
select is(
  (select organization from public.user_profiles
   where id = '72000000-0000-4000-8000-000000000002'),
  'Research Unit B',
  'user B can update their own profile'
);

with deleted as (
  delete from public.user_profiles
  where id = '72000000-0000-4000-8000-000000000002'
  returning id
)
select is(
  (select count(*)::integer from deleted),
  1,
  'user B can delete their own profile'
);

-- User C can create and access only their own profile.
select set_config('request.jwt.claim.sub', '73000000-0000-4000-8000-000000000003', true);
select set_config(
  'request.jwt.claims',
  '{"sub":"73000000-0000-4000-8000-000000000003","role":"authenticated"}',
  true
);
insert into public.user_profiles (id, email, full_name, organization, role)
values (
  '73000000-0000-4000-8000-000000000003',
  'profile-user-c@example.invalid',
  'Profile C',
  'Research Unit C',
  'researcher'
);
select is(
  (select count(*)::integer from public.user_profiles),
  1,
  'user C can insert and read their own profile'
);

with deleted as (
  delete from public.user_profiles
  where id = '73000000-0000-4000-8000-000000000003'
  returning id
)
select is(
  (select count(*)::integer from deleted),
  1,
  'user C can delete their own profile'
);

select * from finish();
rollback;
