-- Upgrade admissions application form: store full application details.
-- Adds a JSONB 'details' column to hold the extended application fields
-- (personal details, entry qualifications, documents checklist, session, etc.)
-- while keeping the core columns intact for existing data and querying.

alter table public.abobo_admissions_enquiries
  add column if not exists details jsonb not null default '{}'::jsonb;

-- Recreate the submit RPC with a p_details jsonb parameter.
drop function if exists public.abobo_submit_admissions_enquiry(text,text,text,text,text,boolean);
create or replace function public.abobo_submit_admissions_enquiry(
  p_full_name text, p_phone text, p_email text, p_programme text, p_message text,
  p_consent boolean, p_details jsonb)
returns text language plpgsql security definer set search_path=public,pg_temp as $$
declare
  v_reference text;
  v_name text := btrim(coalesce(p_full_name,''));
  v_phone text := btrim(coalesce(p_phone,''));
  v_email text := btrim(coalesce(p_email,''));
  v_programme text := btrim(coalesce(p_programme,''));
  v_message text := btrim(coalesce(p_message,''));
  v_details jsonb := coalesce(p_details, '{}'::jsonb);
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
  insert into public.abobo_admissions_enquiries(reference, full_name, phone, email, programme, message, details)
  values (v_reference, v_name, v_phone, v_email, v_programme, v_message, v_details);
  return v_reference;
end;
$$;
revoke all on function public.abobo_submit_admissions_enquiry(text,text,text,text,text,boolean,jsonb) from public, authenticated;
grant execute on function public.abobo_submit_admissions_enquiry(text,text,text,text,text,boolean,jsonb) to anon;

-- Recreate the list RPC to also return the details JSONB.
drop function if exists public.abobo_list_admissions_enquiries();
create or replace function public.abobo_list_admissions_enquiries()
returns table(reference text, created_at timestamptz, full_name text, phone text, email text, programme text, message text, details jsonb)
language plpgsql security definer set search_path=public,pg_temp as $$
begin
  if not public.abobo_staff_is_authorized() then raise exception 'Staff access required' using errcode='42501'; end if;
  insert into public.abobo_staff_activity(actor_id, action, details) values (auth.uid(), 'admissions_viewed', 'Admissions enquiries viewed');
  return query select e.reference, e.created_at, e.full_name, e.phone, e.email, e.programme, e.message, e.details
    from public.abobo_admissions_enquiries e order by e.created_at desc limit 500;
end;
$$;
revoke all on function public.abobo_list_admissions_enquiries() from public, anon;
grant execute on function public.abobo_list_admissions_enquiries() to authenticated;
