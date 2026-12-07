create or replace function public.abobo_staff_has_role() returns boolean language sql stable security definer set search_path=public,pg_temp as $$ select exists (select 1 from public.abobo_staff_members s where s.user_id=auth.uid()); $$;
revoke all on function public.abobo_staff_has_role() from public, anon;
grant execute on function public.abobo_staff_has_role() to authenticated;
create or replace function public.abobo_staff_is_authorized() returns boolean language sql stable security definer set search_path=public,pg_temp as $$ select coalesce(auth.jwt()->>'aal','')='aal2' and public.abobo_staff_has_role(); $$;
revoke all on function public.abobo_staff_is_authorized() from public, anon;
grant execute on function public.abobo_staff_is_authorized() to authenticated;
