-- Roster row editing and deletion, plus durable server events.
-- Adds new staff activity actions for roster updates and deletions,
-- and moves in-memory server events into Supabase so they survive restarts.

-- Extend staff activity action list.
alter table public.abobo_staff_activity drop constraint if exists abobo_staff_activity_action_check;
alter table public.abobo_staff_activity add constraint abobo_staff_activity_action_check check (action in ('admissions_viewed','roster_imported','roster_updated','roster_deleted'));

create or replace function public.abobo_roster_update(p_id uuid, p_full_name text, p_matric_number text, p_programme text)
returns void language plpgsql security definer set search_path=public,pg_temp as $$
declare
  v_name text := btrim(coalesce(p_full_name,''));
  v_matric text := btrim(coalesce(p_matric_number,''));
  v_programme text := btrim(coalesce(p_programme,''));
  v_existing text;
begin
  if not public.abobo_staff_is_authorized() then raise exception 'Staff access required' using errcode='42501'; end if;
  if char_length(v_name) < 2 or char_length(v_name) > 100 then raise exception 'Enter a valid name.' using errcode='22023'; end if;
  if char_length(v_matric) < 3 or char_length(v_matric) > 60 then raise exception 'Enter a valid matric number.' using errcode='22023'; end if;
  if char_length(v_programme) > 80 then raise exception 'Programme is too long.' using errcode='22023'; end if;
  select matric_number into v_existing from public.abobo_student_roster where id = p_id;
  if not found then raise exception 'Roster row not found' using errcode='22023'; end if;
  if lower(btrim(v_matric)) <> lower(btrim(v_existing)) then
    if exists(select 1 from public.abobo_student_roster where id <> p_id and lower(btrim(matric_number)) = lower(btrim(v_matric))) then
      raise exception 'That matric number is already used by another row.' using errcode='22023';
    end if;
  end if;
  update public.abobo_student_roster set full_name = v_name, matric_number = v_matric, programme = v_programme, updated_at = now() where id = p_id;
  insert into public.abobo_staff_activity(actor_id, action, details)
  values (auth.uid(), 'roster_updated', 'Roster row updated: ' || v_matric);
end;
$$;
revoke all on function public.abobo_roster_update(uuid,text,text,text) from public, anon;
grant execute on function public.abobo_roster_update(uuid,text,text,text) to authenticated;

create or replace function public.abobo_roster_delete(p_id uuid)
returns void language plpgsql security definer set search_path=public,pg_temp as $$
declare v_matric text;
begin
  if not public.abobo_staff_is_authorized() then raise exception 'Staff access required' using errcode='42501'; end if;
  select matric_number into v_matric from public.abobo_student_roster where id = p_id;
  if not found then raise exception 'Roster row not found' using errcode='22023'; end if;
  delete from public.abobo_student_roster where id = p_id;
  insert into public.abobo_staff_activity(actor_id, action, details)
  values (auth.uid(), 'roster_deleted', 'Roster row deleted: ' || v_matric);
end;
$$;
revoke all on function public.abobo_roster_delete(uuid) from public, anon;
grant execute on function public.abobo_roster_delete(uuid) to authenticated;

-- Durable server events so admin operations survive process restarts.
create table public.abobo_server_events (
  id bigint generated always as identity primary key,
  occurred_at timestamptz not null default now(),
  label text not null check (char_length(label) between 1 and 120),
  details text not null default '' check (char_length(details) <= 200)
);
alter table public.abobo_server_events enable row level security;
revoke all on public.abobo_server_events from public, anon, authenticated;

create or replace function public.abobo_append_server_event(p_label text, p_details text default '')
returns void language plpgsql security definer set search_path=public,pg_temp as $$
declare v_label text := btrim(coalesce(p_label,''));
begin
  if char_length(v_label) < 1 or char_length(v_label) > 120 then return; end if;
  insert into public.abobo_server_events(label, details) values (left(v_label,120), left(btrim(coalesce(p_details,'')),200));
end;
$$;
revoke all on function public.abobo_append_server_event(text, text) from public, anon, authenticated;
grant execute on function public.abobo_append_server_event(text, text) to service_role;

create or replace function public.abobo_server_events(p_limit integer default 100)
returns table(occurred_at timestamptz, label text, details text)
language plpgsql security definer set search_path=public,pg_temp as $$
declare v_limit integer := least(greatest(coalesce(p_limit, 100), 1), 200);
begin
  if not public.abobo_admin_is_authorized() then raise exception 'Administrator access required' using errcode='42501'; end if;
  return query select e.occurred_at, e.label, e.details from public.abobo_server_events e order by e.occurred_at desc, e.id desc limit v_limit;
end;
$$;
revoke all on function public.abobo_server_events(integer) from public, anon;
grant execute on function public.abobo_server_events(integer) to authenticated;
