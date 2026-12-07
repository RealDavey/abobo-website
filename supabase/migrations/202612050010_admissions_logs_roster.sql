-- Admissions storage in Supabase, durable staff activity logs, and student roster.
-- Admissions enquiries are submitted through the website server (validated and rate-limited)
-- and stored here. Staff read them through a staff-only RPC. No public read access.

create table public.abobo_admissions_enquiries (
  id bigint generated always as identity primary key,
  reference text not null unique,
  created_at timestamptz not null default now(),
  full_name text not null check (char_length(btrim(full_name)) between 2 and 100),
  phone text not null check (char_length(btrim(phone)) between 7 and 25),
  email text not null default '' check (char_length(email) <= 254),
  programme text not null check (programme in ('Community Health Technology','Public Health Technology','Medical Laboratory Technology','Pharmaceutical Technology','Health Information Management','Health Care Administration','Health Services Management','Undecided')),
  message text not null default '' check (char_length(message) <= 1000)
);
alter table public.abobo_admissions_enquiries enable row level security;
revoke all on public.abobo_admissions_enquiries from public, anon, authenticated;

create table public.abobo_staff_activity (
  id bigint generated always as identity primary key,
  actor_id uuid not null references auth.users(id) on delete cascade,
  action text not null check (action in ('admissions_viewed','roster_imported')),
  details text not null default '' check (char_length(details) <= 200),
  occurred_at timestamptz not null default now()
);
alter table public.abobo_staff_activity enable row level security;
revoke all on public.abobo_staff_activity from public, anon, authenticated;

create or replace function public.abobo_submit_admissions_enquiry(p_full_name text, p_phone text, p_email text, p_programme text, p_message text, p_consent boolean)
returns text language plpgsql security definer set search_path=public,pg_temp as $$
declare
  v_reference text;
  v_name text := btrim(coalesce(p_full_name,''));
  v_phone text := btrim(coalesce(p_phone,''));
  v_email text := btrim(coalesce(p_email,''));
  v_programme text := btrim(coalesce(p_programme,''));
  v_message text := btrim(coalesce(p_message,''));
  v_recent_phone integer;
  v_recent_email integer;
begin
  if p_consent is distinct from true then raise exception 'Please agree to the data notice.' using errcode='22023'; end if;
  if char_length(v_name) < 2 or char_length(v_name) > 100 then raise exception 'Enter a valid name.' using errcode='22023'; end if;
  if v_phone !~ '^\+?[0-9() .-]{7,25}$' or length(regexp_replace(v_phone,'\D','','g')) < 7 then raise exception 'Enter a valid telephone number.' using errcode='22023'; end if;
  if v_email <> '' and v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then raise exception 'Enter a valid email address.' using errcode='22023'; end if;
  if v_programme not in ('Community Health Technology','Public Health Technology','Medical Laboratory Technology','Pharmaceutical Technology','Health Information Management','Health Care Administration','Health Services Management','Undecided') then raise exception 'Choose a programme from the list.' using errcode='22023'; end if;
  if char_length(v_message) > 1000 then raise exception 'Message is too long.' using errcode='22023'; end if;
  select count(*) into v_recent_phone from public.abobo_admissions_enquiries where phone = v_phone and created_at >= now() - interval '1 hour';
  if v_recent_phone >= 3 then raise exception 'Too many submissions. Please try again later.' using errcode='42501'; end if;
  if v_email <> '' then
    select count(*) into v_recent_email from public.abobo_admissions_enquiries where email = v_email and created_at >= now() - interval '1 hour';
    if v_recent_email >= 3 then raise exception 'Too many submissions. Please try again later.' using errcode='42501'; end if;
  end if;
  v_reference := 'AB-' || upper(substr(md5(gen_random_uuid()::text || clock_timestamp()::text), 1, 10));
  insert into public.abobo_admissions_enquiries(reference, full_name, phone, email, programme, message)
  values (v_reference, v_name, v_phone, v_email, v_programme, v_message);
  return v_reference;
end;
$$;
revoke all on function public.abobo_submit_admissions_enquiry(text,text,text,text,text,boolean) from public, authenticated;
grant execute on function public.abobo_submit_admissions_enquiry(text,text,text,text,text,boolean) to anon;

create or replace function public.abobo_list_admissions_enquiries()
returns table(reference text, created_at timestamptz, full_name text, phone text, email text, programme text, message text)
language plpgsql security definer set search_path=public,pg_temp as $$
begin
  if not public.abobo_staff_is_authorized() then raise exception 'Staff access required' using errcode='42501'; end if;
  insert into public.abobo_staff_activity(actor_id, action, details) values (auth.uid(), 'admissions_viewed', 'Admissions enquiries viewed');
  return query select e.reference, e.created_at, e.full_name, e.phone, e.email, e.programme, e.message
    from public.abobo_admissions_enquiries e order by e.created_at desc limit 500;
end;
$$;
revoke all on function public.abobo_list_admissions_enquiries() from public, anon;
grant execute on function public.abobo_list_admissions_enquiries() to authenticated;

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
           sa.action,
           sa.details
    from public.abobo_staff_activity sa
    join auth.users u on u.id = sa.actor_id
    left join public.abobo_managed_staff m on m.user_id = sa.actor_id
    order by occurred_at desc limit v_limit;
end;
$$;
revoke all on function public.abobo_admin_activity_log(integer) from public, anon;
grant execute on function public.abobo_admin_activity_log(integer) to authenticated;

create table public.abobo_student_roster (
  id uuid primary key default gen_random_uuid(),
  full_name text not null check (char_length(btrim(full_name)) between 2 and 100),
  matric_number text not null check (char_length(btrim(matric_number)) between 3 and 60),
  programme text not null default '' check (char_length(programme) <= 80),
  created_by uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create unique index abobo_roster_matric_unique on public.abobo_student_roster (lower(btrim(matric_number)));
create index abobo_roster_name_idx on public.abobo_student_roster (lower(full_name));
alter table public.abobo_student_roster enable row level security;
revoke all on public.abobo_student_roster from public, anon, authenticated;

create table public.abobo_roster_imports (
  id uuid primary key default gen_random_uuid(),
  file_name text not null default '' check (char_length(file_name) <= 120),
  row_count integer not null check (row_count between 0 and 1000),
  inserted_count integer not null default 0,
  updated_count integer not null default 0,
  skipped_count integer not null default 0,
  uploaded_by uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
alter table public.abobo_roster_imports enable row level security;
revoke all on public.abobo_roster_imports from public, anon, authenticated;

create or replace function public.abobo_roster_import(p_rows jsonb, p_file_name text default '')
returns table(inserted_count integer, updated_count integer, skipped_count integer, total_count integer)
language plpgsql security definer set search_path=public,pg_temp as $$
declare
  r jsonb;
  v_name text;
  v_matric text;
  v_programme text;
  v_inserted integer := 0;
  v_updated integer := 0;
  v_skipped integer := 0;
  v_total integer;
  v_existed boolean;
begin
  if not public.abobo_staff_is_authorized() then raise exception 'Staff access required' using errcode='42501'; end if;
  if p_rows is null or jsonb_typeof(p_rows) <> 'array' then raise exception 'Invalid roster data.' using errcode='22023'; end if;
  v_total := jsonb_array_length(p_rows);
  if v_total > 1000 then raise exception 'Roster file has too many rows. Maximum 1,000.' using errcode='22023'; end if;
  for r in select * from jsonb_array_elements(p_rows) loop
    if jsonb_typeof(r) <> 'object' then v_skipped := v_skipped + 1; continue; end if;
    v_name := btrim(coalesce(r->>'full_name', ''));
    v_matric := btrim(coalesce(r->>'matric_number', ''));
    v_programme := btrim(coalesce(r->>'programme', ''));
    if char_length(v_name) < 2 or char_length(v_name) > 100 or char_length(v_matric) < 3 or char_length(v_matric) > 60 or char_length(v_programme) > 80 then
      v_skipped := v_skipped + 1; continue;
    end if;
    select exists(select 1 from public.abobo_student_roster where lower(btrim(matric_number)) = lower(v_matric)) into v_existed;
    insert into public.abobo_student_roster(full_name, matric_number, programme, created_by)
    values (v_name, v_matric, v_programme, auth.uid())
    on conflict (lower(btrim(matric_number))) do update set full_name = excluded.full_name, programme = excluded.programme, updated_at = now(), created_by = auth.uid();
    if v_existed then v_updated := v_updated + 1; else v_inserted := v_inserted + 1; end if;
  end loop;
  insert into public.abobo_roster_imports(file_name, row_count, inserted_count, updated_count, skipped_count, uploaded_by)
  values (left(btrim(coalesce(p_file_name, '')), 120), v_total, v_inserted, v_updated, v_skipped, auth.uid());
  insert into public.abobo_staff_activity(actor_id, action, details)
  values (auth.uid(), 'roster_imported', v_inserted || ' added, ' || v_updated || ' updated, ' || v_skipped || ' skipped');
  return query select v_inserted, v_updated, v_skipped, v_total;
end;
$$;
revoke all on function public.abobo_roster_import(jsonb, text) from public, anon;
grant execute on function public.abobo_roster_import(jsonb, text) to authenticated;

create or replace function public.abobo_roster_list(p_search text default '', p_limit integer default 200)
returns table(id uuid, full_name text, matric_number text, programme text, created_at timestamptz)
language plpgsql security definer set search_path=public,pg_temp as $$
declare
  v_search text := btrim(coalesce(p_search, ''));
  v_limit integer := least(greatest(coalesce(p_limit, 200), 1), 500);
begin
  if not public.abobo_staff_is_authorized() then raise exception 'Staff access required' using errcode='42501'; end if;
  return query select r.id, r.full_name, r.matric_number, r.programme, r.created_at
    from public.abobo_student_roster r
    where v_search = '' or lower(r.full_name) like '%' || lower(v_search) || '%' or lower(r.matric_number) like '%' || lower(v_search) || '%'
    order by r.full_name asc limit v_limit;
end;
$$;
revoke all on function public.abobo_roster_list(text, integer) from public, anon;
grant execute on function public.abobo_roster_list(text, integer) to authenticated;

create or replace function public.abobo_roster_check(p_full_name text, p_matric_number text)
returns table(match_status text, roster_full_name text, roster_programme text)
language plpgsql security definer set search_path=public,pg_temp as $$
declare
  v_name text := btrim(coalesce(p_full_name, ''));
  v_matric text := btrim(coalesce(p_matric_number, ''));
  r record;
begin
  if not public.abobo_staff_is_authorized() then raise exception 'Staff access required' using errcode='42501'; end if;
  select * into r from public.abobo_student_roster where lower(btrim(matric_number)) = lower(v_matric) limit 1;
  if not found then
    return query select 'not_found'::text, null::text, null::text;
    return;
  end if;
  if lower(btrim(r.full_name)) = lower(v_name) then
    return query select 'match'::text, r.full_name, r.programme;
  else
    return query select 'name_mismatch'::text, r.full_name, r.programme;
  end if;
end;
$$;
revoke all on function public.abobo_roster_check(text, text) from public, anon;
grant execute on function public.abobo_roster_check(text, text) to authenticated;

drop function if exists public.abobo_pending_students();
create or replace function public.abobo_pending_students()
returns table(user_id uuid, full_name text, matric_number text, created_at timestamptz, email text, email_verified boolean, roster_status text, roster_full_name text, roster_programme text)
language plpgsql security definer set search_path=public,pg_temp as $$
begin
  if not public.abobo_staff_is_authorized() then raise exception 'Staff access required' using errcode='42501'; end if;
  return query
    select p.user_id, p.full_name, p.matric_number, p.created_at, u.email::text, false,
           case when r.id is null then 'not_found'
                when lower(btrim(r.full_name)) = lower(btrim(p.full_name)) then 'match'
                else 'name_mismatch' end,
           r.full_name, r.programme
    from public.abobo_student_profiles p
    join auth.users u on u.id = p.user_id
    left join public.abobo_student_roster r on lower(btrim(r.matric_number)) = lower(btrim(p.matric_number))
    where p.approval_status = 'pending'
    order by p.created_at asc limit 500;
end;
$$;
revoke all on function public.abobo_pending_students() from public, anon;
grant execute on function public.abobo_pending_students() to authenticated;
