-- Admin email-OTP multi-factor authentication.
-- Uses Supabase's built-in mailer (POST /auth/v1/otp sends an 8-digit code to the
-- admin's confirmed email; POST /auth/v1/verify verifies it). No SMTP or external
-- email provider is required, so setup is simple: an admin enables MFA and receives
-- codes at their account email. A short-lived verification marker gates admin
-- access once MFA is enabled, so a password-only session is no longer sufficient.

-- 1. Track MFA enrollment per admin account.
create table if not exists public.abobo_admin_mfa (
  user_id     uuid primary key references auth.users(id) on delete cascade,
  enabled     boolean not null default false,
  enrolled_at timestamptz not null default now()
);
alter table public.abobo_admin_mfa enable row level security;
revoke all on public.abobo_admin_mfa from public, anon;
grant select, insert, update on public.abobo_admin_mfa to authenticated;
create policy "abobo_admin_mfa_own" on public.abobo_admin_mfa
  for all using (user_id = auth.uid()) with check (user_id = auth.uid());

-- 2. Short-lived MFA verification markers. A marker is created after the admin
--    verifies an email OTP; it grants admin access until it expires.
create table if not exists public.abobo_admin_mfa_sessions (
  user_id     uuid primary key references auth.users(id) on delete cascade,
  verified_at timestamptz not null default now(),
  expires_at  timestamptz not null
);
alter table public.abobo_admin_mfa_sessions enable row level security;
revoke all on public.abobo_admin_mfa_sessions from public, anon;
grant select, insert, update, delete on public.abobo_admin_mfa_sessions to authenticated;
create policy "abobo_admin_mfa_sessions_own" on public.abobo_admin_mfa_sessions
  for all using (user_id = auth.uid()) with check (user_id = auth.uid());

-- 3. Username column on admin members so the login form can map a username to the
--    account email (the email is needed to send the OTP and to sign in).
alter table public.abobo_admin_members add column if not exists username text;

-- Populate usernames for the two existing admin accounts.
update public.abobo_admin_members set username = 'abobo-admin-464039aa'
  where user_id = '33b0fb33-5162-4716-8979-2770273b3b3b';
update public.abobo_admin_members set username = 'abobo-admin-6502bd7d'
  where user_id = 'e9accaf5-3acf-4b32-ac5e-12ce43b4649d';

-- 4. Admin login info: map a username to the account email (pre-login, no auth).
--    Returns null for unknown or non-admin usernames.
create or replace function public.abobo_admin_login_info(p_username text)
returns table(username text, email text)
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  return query
  select m.username::text, u.email::text
  from public.abobo_admin_members m
  join auth.users u on u.id = m.user_id
  where m.username = p_username
    and u.email_confirmed_at is not null;
end;
$$;
revoke all on function public.abobo_admin_login_info(text) from public, anon;
grant execute on function public.abobo_admin_login_info(text) to authenticated, anon;

-- 5. MFA status for the current admin.
create or replace function public.abobo_admin_mfa_status()
returns table(enabled boolean, enrolled_at timestamptz)
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  return query
  select coalesce(m.enabled, false), m.enrolled_at
  from public.abobo_admin_mfa m
  where m.user_id = auth.uid();
end;
$$;
revoke all on function public.abobo_admin_mfa_status() from public, anon;
grant execute on function public.abobo_admin_mfa_status() to authenticated;

-- 6. Enroll MFA for the current admin (requires admin role).
create or replace function public.abobo_admin_mfa_enroll()
returns boolean
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
  begin
    if not public.abobo_admin_has_role() then
      raise exception 'Administrator access required' using errcode = '42501';
    end if;
    insert into public.abobo_admin_mfa (user_id, enabled, enrolled_at)
    values (auth.uid(), true, now())
    on conflict (user_id) do update
      set enabled = true, enrolled_at = now();
    return true;
  end;
$$;
revoke all on function public.abobo_admin_mfa_enroll() from public, anon;
grant execute on function public.abobo_admin_mfa_enroll() to authenticated;

-- 7. Disable MFA for the current admin (requires admin role).
create or replace function public.abobo_admin_mfa_disable()
returns boolean
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
  begin
    if not public.abobo_admin_has_role() then
      raise exception 'Administrator access required' using errcode = '42501';
    end if;
    update public.abobo_admin_mfa set enabled = false where user_id = auth.uid();
    delete from public.abobo_admin_mfa_sessions where user_id = auth.uid();
    return true;
  end;
$$;
revoke all on function public.abobo_admin_mfa_disable() from public, anon;
grant execute on function public.abobo_admin_mfa_disable() to authenticated;

-- 8. Mark the current session as MFA-verified (requires admin role).
--    Called by the frontend after a successful email OTP verification.
create or replace function public.abobo_admin_mfa_complete()
returns boolean
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
  begin
    if not public.abobo_admin_has_role() then
      raise exception 'Administrator access required' using errcode = '42501';
    end if;
    insert into public.abobo_admin_mfa_sessions (user_id, verified_at, expires_at)
    values (auth.uid(), now(), now() + interval '2 hours')
    on conflict (user_id) do update
      set verified_at = now(), expires_at = now() + interval '2 hours';
    -- Drop expired markers for this user.
    delete from public.abobo_admin_mfa_sessions
    where user_id = auth.uid() and expires_at <= now();
    return true;
  end;
$$;
revoke all on function public.abobo_admin_mfa_complete() from public, anon;
grant execute on function public.abobo_admin_mfa_complete() to authenticated;

-- 9. Gate admin authorisation on MFA. When MFA is enabled for an admin, a valid
--    non-expired verification marker is required in addition to the admin role.
create or replace function public.abobo_admin_is_authorized()
returns boolean
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
  declare
    mfa_enabled boolean;
    mfa_ok      boolean;
  begin
    if not public.abobo_admin_has_role() then
      return false;
    end if;
    select enabled into mfa_enabled
    from public.abobo_admin_mfa
    where user_id = auth.uid();
    if not coalesce(mfa_enabled, false) then
      return true;
    end if;
    select exists (
      select 1 from public.abobo_admin_mfa_sessions s
      where s.user_id = auth.uid() and s.expires_at > now()
    ) into mfa_ok;
    return mfa_ok;
  end;
$$;
revoke all on function public.abobo_admin_is_authorized() from public, anon;
grant execute on function public.abobo_admin_is_authorized() to authenticated;
