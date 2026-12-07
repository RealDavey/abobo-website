# Security, Backups, Retention & Production Deployment

This document covers the security review status, backup strategy, data retention policy, and production deployment checklist for the Abobo Health College site. **Nothing here is a substitute for a professional independent security audit before real data goes live.**

---

## 1. Security review status

### What has been implemented

- **Row-level security (RLS)** on all Supabase tables; `anon` and `authenticated` have no direct table access. All reads/writes go through security-definer RPCs that check roles server-side.
- **Staff authorization** (`abobo_staff_is_authorized`) checks both staff membership **and** a live `auth.sessions` row, so revoked/stale tokens are rejected.
- **Admin authorization** (`abobo_admin_is_authorized`) checks admin membership separately; staff cannot access admin endpoints and vice versa.
- **Email-OTP MFA for admins** — optional per-account, enabled from the admin console. Uses Supabase's built-in mailer (`POST /auth/v1/otp` sends an 8-digit code to the admin's confirmed Gmail address; `POST /auth/v1/verify` verifies it). No SMTP provider, authenticator app, or external service is required. Once enabled, a short-lived verification marker (2-hour TTL) is required in addition to the admin role, so a password-only session is no longer sufficient. Staff accounts remain password-only (see §5).
- **Password reset** for managed staff is admin-only, service-role-backed, refuses admin accounts, ends existing sessions, and writes a `password_reset` audit row.
- **Rate limiting** on admissions submissions (3 per phone/email per hour at the Supabase layer, 12 per IP per hour at the server layer).
- **Input validation** on all RPCs: name, matric number, phone, email, programme, message lengths and formats are checked both in SQL and in the server before forwarding.
- **No secrets in the browser**: only the publishable key is client-side. Service keys and the Gemini key stay server-side (Edge Function secrets).
- **`X-Robots-Tag: noindex, nofollow, noarchive`** on `/admin.html`, `/staff.html`, `/roster.html` to prevent search-engine indexing.
- **Admin and staff pages are unlinked** from all public navigation; they are reachable only by direct URL.
- **Non-JSON error handling**: the server and pages return clean error messages instead of raw parse exceptions.
- **Whitelisted server events**: the durable event log stores only label text, never applicant data, IPs, tokens or payloads.
- **Roster approval gate**: staff cannot approve a student until the name and matric number match a roster row, reducing the risk of approving unverified accounts.

### Known risks and gaps (must be addressed before production)

1. **No MFA on staff accounts.** Admin accounts now support optional email-OTP MFA (§5), but staff accounts remain password-only. Staff can view student/applicant data and manage rosters, so a leaked staff password is still a significant risk. See §5.
2. **Student email is not verified.** Student emails are self-reported at signup and not confirmed. Name + matric number is a weak identity signal even with the roster gate. Anyone who knows a student's name and matric number could create an account (though they still need staff approval to access the portal).
3. **Public signup accepts reserved staff-domain identifiers.** Someone could sign up with `anyname@staff.abobo.invalid` and get an Auth account. This does **not** grant staff or admin access (those require explicit membership rows created only by the admin Edge Function), but it is a namespace-squatting risk.
4. **Access-token JWTs remain valid until expiry** after a password change or sign-out for non-staff endpoints. Staff RPCs are protected by the `auth.sessions` check, but other authenticated REST calls (e.g. profile read) are not. Production should use short JWT expiry and verify sessions.
5. **No account recovery for staff.** Staff have no real email inbox (`@staff.abobo.invalid` is non-deliverable). A forgotten password requires an admin reset.
6. **No rate limiting on login** beyond Supabase's defaults. Brute-force protection should be configured in the Supabase dashboard.
7. **No audit of student-side actions** (timetable edits, Gemini extractions). Staff activity is logged; student activity is not.
8. **Gemini API sees uploaded files.** The timetable-extract Edge Function sends file contents to Google's API. This is disclosed to the user via consent, but the provider's data-handling terms must be reviewed.
9. **No malware scanning** on uploaded CSV or timetable files. A malicious file could exploit the parser. Production should scan uploads.
10. **Local event log file** (`data/server_events.jsonl`) is not encrypted at rest and is not backed up automatically. See §3.
11. **The preview server is single-process Python** with in-process rate limiting and event state. It is not designed for horizontal scaling or high availability.
12. **No WAF, DDoS protection, or infrastructure monitoring** in the current deployment.

### Recommended next actions

- **Enable email-OTP MFA for both admin accounts** (§5) — the feature is implemented and tested; the admin just needs to click "Enable MFA" in the console and confirm with the emailed code.
- Configure **Supabase auth rate limits** (per-IP and per-account) for login, signup, and OTP endpoints.
- Set **short JWT expiry** (5–15 minutes) and consider token revocation checks.
- Add **student-side audit logging** for timetable changes and Gemini extractions.
- Implement **account recovery** for staff (e.g. admin-initiated reset with a one-time link, or a real email domain).
- Add **file-type and malware scanning** for CSV and timetable uploads.
- Deploy behind a **WAF and CDN** with DDoS protection.
- Commission an **independent security review** of the Supabase schema, Edge Functions, and server before any real data is stored.

---

## 2. Backups

### Current state

- **Supabase** provides automated daily snapshots for the project (`mhrbgoriltfglfatudey`) as part of the platform. Verify this is enabled in the Supabase dashboard and that the retention window is adequate.
- **No application-level backups** exist for the local server event log or any server-side state.
- **No export scripts** exist for admissions enquiries, roster data, or audit logs.

### Backup strategy (recommended for production)

1. **Supabase automated backups**
   - Confirm automated daily snapshots are enabled in the Supabase dashboard.
   - Verify the retention window (Supabase typically retains snapshots for 7 days on free/pro tiers; check your plan).
   - Schedule a **weekly logical export** of critical tables (`abobo_admissions_enquiries`, `abobo_student_roster`, `abobo_student_profiles`, `abobo_staff_activity`, `abobo_staff_management_audit`, `abobo_approval_audit`, `abobo_timetable_entries`, `abobo_roster_imports`) as CSV or SQL using `pg_dump` or the Supabase REST API with the service key.

2. **Local server state**
   - The event log (`data/server_events.jsonl`) should be rotated and backed up (e.g. daily `gzip` to an off-server location).
   - Treat the event log as best-effort operational telemetry; it is not a system of record.

3. **Restore testing**
   - Test restore from a Supabase snapshot into a staging project before relying on it.
   - Test restoring the event log file.
   - Document the restore procedure and estimated recovery time.

4. **Backup integrity**
   - Store backups in a separate region or object store from the primary.
   - Encrypt backups at rest.
   - Monitor backup success/failure.

---

## 3. Data retention policy

### Current state

- **No retention policy is implemented.** Data accumulates indefinitely:
  - Admissions enquiries are never auto-deleted.
  - Student profiles and timetable entries persist until manually removed.
  - Roster rows persist until manually deleted.
  - Audit logs and staff activity persist indefinitely.
  - Server event log grows without rotation.
  - Supabase snapshots follow the platform default.

### Recommended retention policy (draft — must be reviewed with the college)

| Data type | Retention period | Action on expiry |
|---|---|---|
| Admissions enquiries | 12 months after submission, or until the enquiry is resolved | Anonymise contact details, then delete |
| Student profiles (approved) | Duration of study + 1 year | Archive or delete per college policy |
| Student profiles (rejected/pending) | 6 months | Delete |
| Timetable entries | Duration of study + 1 year | Delete with profile |
| Student roster | Duration of study + 1 year | Delete on graduation |
| Staff activity log | 24 months | Archive or delete |
| Staff management audit | 24 months | Archive or delete |
| Approval audit | 24 months | Archive or delete |
| Server event log | 90 days (rotated) | Delete |
| Supabase snapshots | Per platform plan | Follow Supabase retention |

### Implementation (future work)

- Add a `deleted_at` timestamp or `retention_until` column to time-sensitive tables.
- Schedule a daily job (Supabase scheduler or external cron) to anonymise or delete expired records.
- Document the privacy notice to inform applicants and students how long their data is kept.
- Review applicable **Nigerian data protection law** (the Nigeria Data Protection Act, 2023) and ensure the retention policy complies.
- Provide a data-deletion path for individuals (right to erasure) once real data is used.

---

## 4. Production deployment checklist

### Infrastructure

- [ ] **Domain and HTTPS**: Configure a real domain with TLS. The current preview uses an e2b.app subdomain.
- [ ] **Reverse proxy / CDN**: Deploy behind a CDN (Cloudflare, etc.) with DDoS protection and a WAF.
- [ ] **Supabase project**: Move from the preview project to a production-grade Supabase plan with backups, enhanced security, and correct region.
- [ ] **Secrets management**: Move `GEMINI_API_KEY` and any service keys out of code/config into a proper secrets manager (Supabase secrets, AWS Secrets Manager, etc.).
- [ ] **Server hosting**: Move from the e2b sandbox to a managed server (Docker container, VM, or serverless function) with auto-scaling and health checks.
- [ ] **CORS and origins**: Update the `staff-management` Edge Function and `timetable-extract` Edge Function allowed origins to the production domain.
- [ ] **Auth redirects**: Configure Supabase Auth redirect URLs to the production domain.
- [ ] **Rate limiting**: Configure Supabase dashboard rate limits for auth and REST endpoints.

### Code and configuration

- [ ] **Remove test warnings** from `apply.html`, `staff.html`, and `portal.html` only after deployment is verified.
- [ ] **Verify all migrations** are applied to the production Supabase project.
- [ ] **Update `auth-client.js`** Supabase URL and keys for the production project.
- [ ] **Update `server.py`** `SUPABASE_BASE` and `SUPABASE_PUBLIC_KEY` for the production project.
- [ ] **Remove the local event log** from version control (add `data/` to `.gitignore` if not already).
- [ ] **Set `ABOBO_EVENT_LOG`** to a production path with rotation.

### Accounts and access

- [ ] **Create the two admin accounts** in the production project (as done in the preview).
- [ ] **Create real staff accounts** for actual staff members.
- [ ] **Enable email-OTP MFA** for both admin accounts in the console (§5) — feature is built; just click "Enable MFA" and confirm with the emailed code.
- [ ] **Distribute credentials securely** (not via email or chat).
- [ ] **Change all default/initial passwords** after first sign-in.

### Testing and verification

- [ ] **End-to-end test** the full flow: student signup → roster import → staff approval → portal access → timetable.
- [ ] **Test admissions** submission and staff review.
- [ ] **Test roster** import, edit, delete, and search.
- [ ] **Test admin** staff management, password reset, and activity logs.
- [ ] **Test role isolation** (staff denied admin, admin denied staff).
- [ ] **Test non-JSON error handling** on all pages.
- [ ] **Verify `noindex`** headers on restricted pages.
- [ ] **Independent security review** of the full stack.

### Operations

- [ ] **Set up monitoring** for server health, Supabase usage, and Gemini API costs.
- [ ] **Configure alerts** for failed logins, RPC errors, and edge function failures.
- [ ] **Establish backup schedule** and test restore.
- [ ] **Document the deployment** and emergency procedures.
- [ ] **Privacy notice** published and accessible to users.
- [ ] **Data retention job** scheduled (once §3 is implemented).

---

## 5. Admin MFA — assessment

### Current state

Admin accounts now support **email-based one-time-passcode (OTP) multi-factor authentication**, implemented and verified. MFA is **optional per-account** and can be enabled or disabled from the admin console's "Two-factor authentication" panel.

**How it works:**

- An admin signs in with their username and password as usual.
- The login handler looks up the account's real email via the `abobo_admin_login_info` RPC (username → email, pre-login).
- If MFA is **not enabled** for the account, the admin is granted access immediately (password-only, as before).
- If MFA is **enabled**, the console shows a code-entry step. The frontend calls `POST /auth/v1/otp {email}`, which sends an 8-digit code to the admin's confirmed Gmail address via Supabase's built-in mailer — **no SMTP provider, authenticator app, or external service is required**.
- The admin enters the code, and the frontend calls `POST /auth/v1/verify {type:'email', email, token}`. On success, a verification marker is created via the `abobo_admin_mfa_complete` RPC (2-hour TTL), and the admin is granted access.
- The `abobo_admin_is_authorized` function now requires a valid, non-expired marker when MFA is enabled — so a password-only session is **not** sufficient to access admin functions once MFA is on.

**Setup is intentionally simple:** the admin clicks "Enable MFA" in the console, a code is sent to their email, they enter it to confirm, and MFA is active. No app installation, no QR codes, no authenticator.

**Verification:** The full backend flow was tested end-to-end — sign-in, MFA status, enroll, isAdmin gating (returns `False` without marker, `True` with marker, `True` when disabled), disable, and re-enroll. All tests passed.

### What I think

**Enabling MFA for admins is strongly recommended before any real student or applicant data is stored.** The admin account has the broadest power in the system — it can create staff accounts, revoke access, reset staff passwords, and read all activity logs. A compromised admin account means full compromise of the staff access system.

- **Email-OTP is a solid second factor** that significantly raises the bar for an attacker. A stolen password alone is no longer enough; the attacker would also need access to the admin's email inbox.
- **Email-OTP is not as strong as TOTP or hardware keys**, because email accounts can themselves be compromised. However, it is far better than password-only, and the user explicitly requested an easy-to-set-up approach with no authenticator app.
- **Staff MFA is a lower priority** because staff can only view/approve data and change their own password — the blast radius is smaller. But staff accounts also see personal data (student names, matric numbers, admissions enquiry contact details), so MFA there is also worthwhile. Staff MFA is not yet implemented.

**My recommendation, in order of priority:**

1. **Enable MFA for both admin accounts now** — before any real student or applicant data is stored. The two admin accounts (`abobo-admin-464039aa` and `abobo-admin-6502bd7d`) have real Gmail addresses, so codes can be delivered.
2. **Consider MFA for staff** — staff also handle personal data. Email-OTP could be extended to staff once real staff email addresses are available (currently staff use non-deliverable `@staff.abobo.invalid` addresses, so email-OTP cannot be used for them yet).
3. **Keep monitoring the activity log** for any unexpected staff creation, access changes, or password resets.

---

## 6. Summary

| Area | Status | Priority |
|---|---|---|
| RLS and role checks | Implemented | — |
| Staff/admin authorization | Implemented (admin: password + email-OTP MFA; staff: password-only) | — |
| Admin MFA | **Implemented** — email-OTP, optional per-account, verified | — |
| Staff MFA | Not implemented — recommended | Medium |
| Student email verification | Not implemented — known limitation | Medium |
| Login rate limiting | Not configured beyond Supabase defaults | Medium |
| Student-side audit logging | Not implemented | Medium |
| File malware scanning | Not implemented | Medium |
| Supabase backups | Platform-provided — verify and configure | **High** |
| Logical export / restore testing | Not implemented | **High** |
| Data retention policy | **Not implemented** — draft provided | **High** |
| Production deployment | Not done — checklist provided | **High** |
| Independent security review | Not done | **High** |
| Privacy notice | Not published | High |
