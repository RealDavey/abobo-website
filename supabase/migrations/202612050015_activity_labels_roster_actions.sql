-- Readable labels for the new roster edit/delete activity actions.
create or replace function public.abobo_admin_activity_log(p_limit integer default 100)
returns table(occurred_at timestamptz, actor_username text, activity text, details text)
language plpgsql security definer set search_path=public,pg_temp as $$
declare v_limit integer := least(greatest(coalesce(p_limit, 100), 1), 200);
begin
  if not public.abobo_admin_is_authorized() then raise exception 'Administrator access required' using errcode='42501'; end if;
  return query
    select a.occurred_at,
           coalesce(m.username, split_part(u.email, '@', 1), 'Unknown'),
           'Staff account ' || a.action,
           'Account: ' || coalesce(tm.username, split_part(tu.email, '@', 1), 'Unknown')
    from public.abobo_staff_management_audit a
    join auth.users u on u.id = a.actor_id
    left join public.abobo_managed_staff m on m.user_id = a.actor_id
    join auth.users tu on tu.id = a.staff_user_id
    left join public.abobo_managed_staff tm on tm.user_id = a.staff_user_id
    union all
    select aa.decided_at,
           coalesce(m.username, split_part(u.email, '@', 1), 'Unknown'),
           'Student account ' || aa.decision,
           'Student: ' || p.full_name || ' (' || p.matric_number || ')'
    from public.abobo_approval_audit aa
    join auth.users u on u.id = aa.reviewer_user_id
    left join public.abobo_managed_staff m on m.user_id = aa.reviewer_user_id
    join public.abobo_student_profiles p on p.user_id = aa.student_user_id
    union all
    select sa.occurred_at,
           coalesce(m.username, split_part(u.email, '@', 1), 'Unknown'),
           case sa.action
             when 'admissions_viewed' then 'Admissions viewed'
             when 'roster_imported' then 'Roster imported'
             when 'roster_updated' then 'Roster row updated'
             when 'roster_deleted' then 'Roster row deleted'
             else sa.action
           end,
           sa.details
    from public.abobo_staff_activity sa
    join auth.users u on u.id = sa.actor_id
    left join public.abobo_managed_staff m on m.user_id = sa.actor_id
    order by occurred_at desc limit v_limit;
end;
$$;
revoke all on function public.abobo_admin_activity_log(integer) from public, anon;
grant execute on function public.abobo_admin_activity_log(integer) to authenticated;
