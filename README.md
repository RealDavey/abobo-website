# Abobo Health College — admissions MVP preview

This is a **development preview, not a production deployment**. The admissions form saves enquiries to Supabase. The staff dashboard displays those submissions after password login. Do not use real personal data or payment information in this preview.

## Run locally

Requires Python 3.9+; no third-party packages for the server. From this folder run:

```sh
python3 server.py
```

The website is served on port 8001 by default. `PORT` sets the port. Student approvals and admissions enquiries are in the same staff portal (`/staff.html`) and require an explicitly authorised Supabase staff account and password. `/admin.html` is an unlisted, separately authorised operations console; two admin accounts are provisioned. Admin sign-ins use a password plus an optional email-OTP second factor (a code is sent to the admin's Gmail address — no app or authenticator needed); staff sign-ins use passwords only. The admin can create staff accounts, enable or remove their access, reset a staff password, and view durable staff activity logs. The old shared-password admin routes are removed. See `supabase/README.md` for account setup and limits.

**CBT Practice (AI question generation):** The student portal (`/portal.html`) has a "CBT Practice" view where students ask the AI to generate multiple-choice questions from their course curriculum. The AI first asks clarifying questions (difficulty, exam/test prep, number of questions) to tailor the output, then generates CBT-style multiple-choice questions. **Curriculum is fetched online from NBTE** (National Board for Technical Education) official curriculum PDFs — the Edge Function downloads the NBTE document for the selected course, extracts the curriculum text via Gemini, caches it in the database, and uses it as context for question generation. Staff/admin can also manage curriculum manually at the unlisted `/curriculum.html` page, where NBTE-sourced entries are tagged with their source URL. `/upload.html` is a temporary image upload page for collecting site photos (school gate, lab, etc.).

This is a development preview, not a production deployment; no real personal data should be entered. The interest form does not accept documents or payments.

## Security, backups, retention & deployment

See **`SECURITY.md`** for the full security review status, backup strategy, data retention policy, production deployment checklist, and the admin MFA assessment.

## Before using real applicant information

- Obtain the college's verified application process, current programme approvals and a privacy notice. Update the form and site content accordingly. Do not promise offers or results.
- Deploy on a maintained server over HTTPS with a persistent, encrypted database and encrypted backups; use strong unique admin passwords and access-limited infrastructure. Do not commit secrets or the database to a public repository.
- Add individual staff accounts with MFA, audited access, proper account recovery, production-grade rate limiting, security monitoring and appropriate anti-spam protections. In-memory rate limiting and the preview server are not sufficient for production.
- Define data retention and deletion, access rules and an applicant-facing privacy notice, with qualified review of applicable Nigerian data protection requirements.
- Add reliable delivery/workflow for the admissions team, test backup and restore, and remove the test warnings only after deployment and a security review.
- Replace illustrative photos when the college supplies real images. Verify contact details, location and institutional claims before publication.

## Student portal (testing stage)

`portal.html` has been connected to Supabase Auth with sign-up, sign-in and staff review (no student email verification). The `staff.html` page provides review controls using an individual staff account authorised in the separate college project. Student approvals are now gated by a connected student roster: a staff member must import the roster and the applicant's name and matric number must match before approval. `roster.html` is a staff-only roster page with CSV import, search, per-row editing and deletion. This is not production-ready: staff accounts can now be created by an authorised admin, and independent security review is still required. See `supabase/README.md` for bootstrap and launch details.

The timetable saves entries to the private Supabase table for approved accounts. Gemini extraction for PDF and common images is deployed and suggestions must be reviewed before saving. Synthetic-account tests checked cross-user isolation; independent security review is still required before production. Reminder notifications only work while the page stays open, subject to browser behaviour; the alarm setting is a future preference. Use fictional timetable information in this preview.

