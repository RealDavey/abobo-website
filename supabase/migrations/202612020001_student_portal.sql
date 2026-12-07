-- College portal foundation. Apply only to the explicitly selected project.
-- No automatic approval: a staff member must verify each request independently.
create table public.abobo_student_profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  full_name text not null check (char_length(btrim(full_name)) between 2 and 100),
  matric_number text not null check (char_length(btrim(matric_number)) between 3 and 60),
  approval_status text not null default 'pending' check (approval_status in ('pending','approved','rejected')),
  created_at timestamptz not null default now(),
  reviewed_at timestamptz
);
alter table public.abobo_student_profiles enable row level security;
revoke all on public.abobo_student_profiles from anon, authenticated;
grant select on public.abobo_student_profiles to authenticated;
create policy "Students can read only their own profile" on public.abobo_student_profiles
  for select to authenticated using (user_id = auth.uid());

-- Metadata is untrusted; always create pending. Never take approval from signup metadata.
create or replace function public.abobo_profile_on_signup() returns trigger
language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if new.raw_user_meta_data->>'app' = 'abobo_student_portal' then
    insert into public.abobo_student_profiles(user_id,full_name,matric_number)
    values(new.id, left(btrim(coalesce(new.raw_user_meta_data->>'full_name','')),100),
                  left(btrim(coalesce(new.raw_user_meta_data->>'matric_number','')),60));
  end if;
  return new;
end;
$$;
revoke all on function public.abobo_profile_on_signup() from public, anon, authenticated;
create trigger abobo_after_student_signup after insert on auth.users
for each row execute function public.abobo_profile_on_signup();

create or replace function public.abobo_is_approved() returns boolean
language sql stable security definer set search_path=public,pg_temp as $$
  select exists(select 1 from public.abobo_student_profiles p where p.user_id=auth.uid() and p.approval_status='approved');
$$;
revoke all on function public.abobo_is_approved() from public, anon;
grant execute on function public.abobo_is_approved() to authenticated;

create table public.abobo_timetable_entries (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
 day smallint not null check(day between 1 and 7),
 start_time time not null, end_time time not null,
 course text not null check(char_length(btrim(course)) between 1 and 100),
 venue text not null default '' check(char_length(venue)<=80),
 reminder_enabled boolean not null default false,
 reminder_minutes smallint not null default 15 check(reminder_minutes in (0,5,10,15,30,60)),
 alarm_requested boolean not null default false,
 created_at timestamptz not null default now(),
 check(end_time > start_time)
);
alter table public.abobo_timetable_entries enable row level security;
revoke all on public.abobo_timetable_entries from anon, authenticated;
grant select,insert,update,delete on public.abobo_timetable_entries to authenticated;
create policy "Approved students read own classes" on public.abobo_timetable_entries for select to authenticated using (user_id=auth.uid() and public.abobo_is_approved());
create policy "Approved students add own classes" on public.abobo_timetable_entries for insert to authenticated with check (user_id=auth.uid() and public.abobo_is_approved());
create policy "Approved students update own classes" on public.abobo_timetable_entries for update to authenticated using (user_id=auth.uid() and public.abobo_is_approved()) with check (user_id=auth.uid() and public.abobo_is_approved());
create policy "Approved students remove own classes" on public.abobo_timetable_entries for delete to authenticated using (user_id=auth.uid() and public.abobo_is_approved());
