-- Check that the staff session still exists, so revoked sessions cannot keep using staff RPCs.
create or replace function public.abobo_staff_is_authorized() returns boolean language sql stable security definer set search_path=public,pg_temp as $$ select public.abobo_staff_has_role() and exists(select 1 from auth.sessions s where s.user_id=auth.uid() and s.id::text=auth.jwt()->>'session_id'); $$;
revoke all on function public.abobo_staff_is_authorized() from public,anon; grant execute on function public.abobo_staff_is_authorized() to authenticated;
create or replace function public.abobo_managed_staff_reset_allowed(p_user_id uuid,p_actor uuid) returns boolean language sql stable security definer set search_path=public,pg_temp as $$ select exists(select 1 from public.abobo_admin_members where user_id=p_actor) and exists(select 1 from public.abobo_managed_staff where user_id=p_user_id) and not exists(select 1 from public.abobo_admin_members where user_id=p_user_id); $$;
revoke all on function public.abobo_managed_staff_reset_allowed(uuid,uuid) from public,anon,authenticated;
grant execute on function public.abobo_managed_staff_reset_allowed(uuid,uuid) to service_role;
