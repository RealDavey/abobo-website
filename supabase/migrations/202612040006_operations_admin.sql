-- Operation admins are separate from staff and must be explicitly assigned by the project owner.
create table public.abobo_admin_members (user_id uuid primary key references auth.users(id) on delete cascade, created_at timestamptz not null default now());
alter table public.abobo_admin_members enable row level security;
revoke all on public.abobo_admin_members from public, anon, authenticated;
create or replace function public.abobo_admin_has_role() returns boolean language sql stable security definer set search_path=public,pg_temp as $$ select exists (select 1 from public.abobo_admin_members a where a.user_id=auth.uid()); $$;
revoke all on function public.abobo_admin_has_role() from public, anon;
grant execute on function public.abobo_admin_has_role() to authenticated;
create or replace function public.abobo_admin_is_authorized() returns boolean language sql stable security definer set search_path=public,pg_temp as $$ select coalesce(auth.jwt()->>'aal','')='aal2' and public.abobo_admin_has_role(); $$;
revoke all on function public.abobo_admin_is_authorized() from public, anon;
grant execute on function public.abobo_admin_is_authorized() to authenticated;
