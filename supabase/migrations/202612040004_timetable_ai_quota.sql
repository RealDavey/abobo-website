create table public.abobo_ai_usage (id bigint generated always as identity primary key, user_id uuid not null references auth.users(id) on delete cascade, requested_at timestamptz not null default now());
create index abobo_ai_usage_user_time on public.abobo_ai_usage(user_id,requested_at);
alter table public.abobo_ai_usage enable row level security;
revoke all on public.abobo_ai_usage from public, anon, authenticated;
create or replace function public.abobo_ai_take_quota() returns boolean language plpgsql security definer set search_path=public,pg_temp as $$ declare recent integer; daily integer; begin if not public.abobo_is_approved() then raise exception 'Approved account required' using errcode='42501'; end if; perform pg_advisory_xact_lock(hashtextextended(auth.uid()::text, 731)); delete from public.abobo_ai_usage where user_id=auth.uid() and requested_at<now()-interval '2 days'; select count(*) filter (where requested_at>=now()-interval '1 minute'), count(*) filter (where requested_at>=now()-interval '24 hours') into recent,daily from public.abobo_ai_usage where user_id=auth.uid(); if recent>=3 or daily>=12 then return false; end if; insert into public.abobo_ai_usage(user_id) values(auth.uid()); return true; end; $$;
revoke all on function public.abobo_ai_take_quota() from public, anon;
grant execute on function public.abobo_ai_take_quota() to authenticated;
