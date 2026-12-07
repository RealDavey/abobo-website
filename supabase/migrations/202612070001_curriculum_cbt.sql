-- Curriculum storage and CBT (Computer-Based Test) question generation support.
-- The curriculum table stores course syllabus content that the AI uses as context
-- when generating CBT-style multiple-choice questions for students.

-- 1. Curriculum: course syllabus content for AI question generation.
create table if not exists public.abobo_curriculum (
  id          uuid primary key default gen_random_uuid(),
  course_name text not null,
  content     text not null,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
alter table public.abobo_curriculum enable row level security;
revoke all on public.abobo_curriculum from public, anon;
-- Students can read curriculum content (needed as context for AI generation)
grant select on public.abobo_curriculum to authenticated;
-- Staff and admin can add/edit curriculum
grant insert, update, delete on public.abobo_curriculum to authenticated;
create policy "abobo_curriculum_select" on public.abobo_curriculum
  for select using (true);
create policy "abobo_curriculum_write" on public.abobo_curriculum
  for all using (
    -- Only staff or admin can write
    public.abobo_staff_has_role() or public.abobo_admin_has_role()
  ) with check (
    public.abobo_staff_has_role() or public.abobo_admin_has_role()
  );

-- 2. RPC: list curriculum entries (course name + content, limited)
create or replace function public.abobo_curriculum_list(p_limit int default 200)
returns table(id uuid, course_name text, content text, updated_at timestamptz)
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  return query
  select c.id::uuid, c.course_name::text, c.content::text, c.updated_at
  from public.abobo_curriculum c
  order by c.updated_at desc
  limit p_limit;
end;
$$;
revoke all on function public.abobo_curriculum_list(int) from public, anon;
grant execute on function public.abobo_curriculum_list(int) to authenticated;

-- 3. RPC: get curriculum for a specific course (used by the CBT Edge Function)
create or replace function public.abobo_curriculum_get(p_course text)
returns table(course_name text, content text)
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  return query
  select c.course_name::text, c.content::text
  from public.abobo_curriculum c
  where lower(c.course_name) = lower(p_course)
  order by c.updated_at desc
  limit 1;
end;
$$;
revoke all on function public.abobo_curriculum_get(text) from public, anon;
grant execute on function public.abobo_curriculum_get(text) to authenticated;

-- 4. RPC: save/update curriculum entry (staff/admin only)
create or replace function public.abobo_curriculum_save(
  p_course text,
  p_content text
)
returns uuid
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_id uuid;
begin
  if not (public.abobo_staff_has_role() or public.abobo_admin_has_role()) then
    raise exception 'Staff or admin access required' using errcode = '42501';
  end if;
  if coalesce(p_course, '') = '' or length(p_course) > 120 then
    raise exception 'A course name is required (max 120 characters).' using errcode = '22023';
  end if;
  if coalesce(p_content, '') = '' or length(p_content) > 20000 then
    raise exception 'Curriculum content is required (max 20000 characters).' using errcode = '22023';
  end if;
  -- Update existing or insert new
  select id into v_id from public.abobo_curriculum
  where lower(course_name) = lower(p_course)
  order by updated_at desc limit 1;
  if v_id is not null then
    update public.abobo_curriculum
    set content = p_content, updated_at = now()
    where id = v_id;
  else
    insert into public.abobo_curriculum (course_name, content)
    values (p_course, p_content)
    returning id into v_id;
  end if;
  return v_id;
end;
$$;
revoke all on function public.abobo_curriculum_save(text, text) from public, anon;
grant execute on function public.abobo_curriculum_save(text, text) to authenticated;

-- 5. RPC: delete a curriculum entry (staff/admin only)
create or replace function public.abobo_curriculum_delete(p_id uuid)
returns boolean
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
begin
  if not (public.abobo_staff_has_role() or public.abobo_admin_has_role()) then
    raise exception 'Staff or admin access required' using errcode = '42501';
  end if;
  delete from public.abobo_curriculum where id = p_id;
  return true;
end;
$$;
revoke all on function public.abobo_curriculum_delete(uuid) from public, anon;
grant execute on function public.abobo_curriculum_delete(uuid) to authenticated;
