-- Preview operations console: password-only sessions are accepted for explicitly assigned admins.
-- Staff authorisation continues to require MFA.
create or replace function public.abobo_admin_is_authorized() returns boolean language sql stable security definer set search_path=public,pg_temp as $$ select public.abobo_admin_has_role(); $$;
revoke all on function public.abobo_admin_is_authorized() from public, anon;
grant execute on function public.abobo_admin_is_authorized() to authenticated;
