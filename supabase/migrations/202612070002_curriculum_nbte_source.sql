-- Curriculum source tracking: curriculum content can be fetched from NBTE
-- (National Board for Technical Education) online instead of manually entered.
-- Add source and source_url columns to distinguish NBTE-fetched content from
-- manually entered content, and to record where each entry came from.

alter table public.abobo_curriculum add column if not exists source text not null default 'manual';
alter table public.abobo_curriculum add column if not exists source_url text;

-- Update existing entries to mark them as manual.
update public.abobo_curriculum set source = 'manual' where source is null or source = '';

-- RPC: fetch and cache curriculum from NBTE for a given course.
-- The Edge Function calls this after extracting content from the NBTE PDF via Gemini.
create or replace function public.abobo_curriculum_fetch_nbte(p_course text, p_content text, p_source_url text)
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
  if coalesce(p_source_url, '') = '' or length(p_source_url) > 500 then
    raise exception 'A source URL is required (max 500 characters).' using errcode = '22023';
  end if;
  -- Update existing NBTE entry or insert new one
  select id into v_id from public.abobo_curriculum
  where lower(course_name) = lower(p_course) and source = 'nbte'
  order by updated_at desc limit 1;
  if v_id is not null then
    update public.abobo_curriculum
    set content = p_content, source_url = p_source_url, updated_at = now()
    where id = v_id;
  else
    insert into public.abobo_curriculum (course_name, content, source, source_url)
    values (p_course, p_content, 'nbte', p_source_url)
    returning id into v_id;
  end if;
  return v_id;
end;
$$;
revoke all on function public.abobo_curriculum_fetch_nbte(text, text, text) from public, anon;
grant execute on function public.abobo_curriculum_fetch_nbte(text, text, text) to authenticated;

-- Update abobo_curriculum_get to also return source and source_url
drop function if exists public.abobo_curriculum_get(text);
create or replace function public.abobo_curriculum_get(p_course text)
returns table(course_name text, content text, source text, source_url text)
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  return query
  select c.course_name::text, c.content::text, c.source::text, c.source_url::text
  from public.abobo_curriculum c
  where lower(c.course_name) = lower(p_course)
  order by c.updated_at desc
  limit 1;
end;
$$;
revoke all on function public.abobo_curriculum_get(text) from public, anon;
grant execute on function public.abobo_curriculum_get(text) to authenticated;

-- Update abobo_curriculum_list to also return source and source_url
drop function if exists public.abobo_curriculum_list(int);
create or replace function public.abobo_curriculum_list(p_limit int default 200)
returns table(id uuid, course_name text, content text, source text, source_url text, updated_at timestamptz)
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  return query
  select c.id::uuid, c.course_name::text, c.content::text, c.source::text, c.source_url::text, c.updated_at
  from public.abobo_curriculum c
  order by c.updated_at desc
  limit p_limit;
end;
$$;
revoke all on function public.abobo_curriculum_list(int) from public, anon;
grant execute on function public.abobo_curriculum_list(int) to authenticated;
