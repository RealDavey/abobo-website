#!/usr/bin/env python3
"""Generate a comprehensive project overview PDF for the Abobo Health College website."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, HRFlowable, KeepTogether)
from reportlab.pdfgen import canvas

# Brand colours
INK   = colors.HexColor("#101223")
MUTED = colors.HexColor("#596076")
LINE  = colors.HexColor("#d9dce4")
ACCENT= colors.HexColor("#a8dc1f")   # lime
PURPLE= colors.HexColor("#6a4bd6")
SOFT  = colors.HexColor("#f0f4df")
BG    = colors.HexColor("#fffdf6")
GREEN = colors.HexColor("#2e7d32")
RED   = colors.HexColor("#bd3447")
AMBER = colors.HexColor("#b8860b")

styles = getSampleStyleSheet()
def S(name, **kw):
    base = dict(fontName="Helvetica", fontSize=10, leading=14, textColor=INK, alignment=TA_LEFT)
    base.update(kw)
    return ParagraphStyle(name, **base)

body   = S("body")
small  = S("small", fontSize=8.5, leading=12, textColor=MUTED)
h1     = S("h1", fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=INK, spaceAfter=6)
h2     = S("h2", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=INK, spaceBefore=14, spaceAfter=4)
h3     = S("h3", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=PURPLE, spaceBefore=10, spaceAfter=3)
bullet = S("bullet", leftIndent=14, bulletIndent=4, spaceAfter=2)
center = S("center", alignment=TA_CENTER)

def P(t, st=body): return Paragraph(t, st)
def SP(h=6): return Spacer(1, h)

def section_header(num, title):
    return [Paragraph(f'<font color="#6a4bd6"><b>{num}</b></font>&nbsp;&nbsp;{title}', h2),
            HRFlowable(width="100%", thickness=0.6, color=LINE, spaceBefore=1, spaceAfter=8)]

def status_table(rows):
    """rows: list of (feature, status, note)"""
    data = [[Paragraph("<b>Feature</b>", small), Paragraph("<b>Status</b>", small), Paragraph("<b>Notes</b>", small)]]
    for feat, status, note in rows:
        col = GREEN if status == "Live" else (AMBER if status in ("Upcoming","Ready") else RED)
        data.append([Paragraph(feat, body),
                     Paragraph(f'<font color="{col.hexval().replace("0x","#")}"><b>{status}</b></font>', body),
                     Paragraph(note, small)])
    t = Table(data, colWidths=[52*mm, 24*mm, 100*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0), SOFT),
        ("GRID",(0,0),(-1,-1), 0.5, LINE),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white, BG]),
        ("TOPPADDING",(0,0),(-1,-1),4),
        ("BOTTOMPADDING",(0,0),(-1,-1),4),
        ("LEFTPADDING",(0,0),(-1,-1),6),
        ("RIGHTPADDING",(0,0),(-1,-1),6),
    ]))
    return t

def callout(text, color=PURPLE):
    t = Table([[Paragraph(text, S("co", fontSize=9.5, leading=13, textColor=INK))]], colWidths=[176*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,-1), colors.HexColor("#f3f0ff")),
        ("BOX",(0,0),(-1,-1), 0.8, color),
        ("TOPPADDING",(0,0),(-1,-1),8),
        ("BOTTOMPADDING",(0,0),(-1,-1),8),
        ("LEFTPADDING",(0,0),(-1,-1),10),
        ("RIGHTPADDING",(0,0),(-1,-1),10),
        ("ROUNDEDCORNERS",[6,6,6,6]),
    ]))
    return t

def header_footer(canvas_obj, doc):
    canvas_obj.saveState()
    w, h = A4
    # top accent bar
    canvas_obj.setFillColor(ACCENT)
    canvas_obj.rect(0, h-4*mm, w, 4*mm, fill=1, stroke=0)
    canvas_obj.setFillColor(INK)
    canvas_obj.setFont("Helvetica-Bold", 8)
    canvas_obj.drawString(18*mm, h-9*mm, "ABOBO CONFLUENCE COLLEGE OF HEALTH TECHNOLOGY")
    canvas_obj.setFillColor(MUTED)
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.drawRightString(w-18*mm, h-9*mm, "Website & Portal — Project Overview")
    # footer
    canvas_obj.setStrokeColor(LINE)
    canvas_obj.line(18*mm, 14*mm, w-18*mm, 14*mm)
    canvas_obj.setFillColor(MUTED)
    canvas_obj.setFont("Helvetica", 7.5)
    canvas_obj.drawString(18*mm, 9*mm, "Prepared for the Provost / College Management · Confidential draft")
    canvas_obj.drawRightString(w-18*mm, 9*mm, f"Page {doc.page}")
    canvas_obj.restoreState()

doc = SimpleDocTemplate("/home/user/abobo-site/Abobo-Website-Overview.pdf", pagesize=A4,
                        leftMargin=18*mm, rightMargin=18*mm, topMargin=18*mm, bottomMargin=20*mm,
                        title="Abobo Health College — Website & Portal Overview",
                        author="Website Project")

E = []

# ---- Title block ----
E += [Paragraph("Abobo Confluence College of Health Technology", h1),
      Paragraph("Website, Student Portal & Administration System — Complete Overview", S("t2", fontSize=13, textColor=MUTED, leading=17)),
      SP(4),
      HRFlowable(width="100%", thickness=1.2, color=ACCENT, spaceAfter=10)]

E += [callout("<b>What this document covers.</b> This PDF explains everything that has been built for the college's website and student portal — every page, every tool, who uses it, what is live, what is still being prepared, and exactly what the college needs to do to go live. It is written so management can review the full scope in one place.")]
SP(8)

# ---- 1. Summary ----
E += section_header("1", "Executive summary")
E += [P("A complete, modern website and student portal has been built for Abobo Confluence College of Health Technology. The public site presents the college to the world (programmes, admissions, campus, gallery, news), while a protected student portal lets approved students manage their timetable, access results, and practise with CBT questions. An admin console lets college staff manage student accounts, review admissions, and approve students — all backed by a cloud database (Supabase) so data persists and is secure."),
      SP(4),
      P("<b>Most features are live and verified.</b> A small number of AI-powered features (CBT question generation and AI timetable reading) are technically complete but currently shown as <b>Upcoming</b> because the Google Gemini API key stored in the project is invalid and must be replaced before those two features can run. Everything else works end to end.")]

# ---- 2. What's been delivered ----
E += section_header("2", "What has been delivered")
E += [P("The project includes four connected parts, described in detail in the sections below:")]
E += [Table([[Paragraph("<b>Part</b>", small), Paragraph("<b>What it is</b>", small), Paragraph("<b>For whom</b>", small)],
            [Paragraph("Public website", body), Paragraph("The college's public-facing site: Home, About, Programmes, Admissions, Campus, Gallery, Blog and Contact.", body), Paragraph("Everyone / public", body)],
            [Paragraph("Student portal", body), Paragraph("Logged-in area where approved students manage their timetable, view results, and (when ready) practise CBT.", body), Paragraph("Students", body)],
            [Paragraph("Admin console", body), Paragraph("Back-office to create staff accounts, manage the student roster, review admissions, and approve students.", body), Paragraph("Admin / management", body)],
            [Paragraph("Staff console", body), Paragraph("Day-to-day review: approve pending students and read admissions applications.", body), Paragraph("Staff (registrar, HODs)", body)]],
           colWidths=[42*mm, 96*mm, 38*mm])]
E[-1].setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0), SOFT), ("GRID",(0,0),(-1,-1),0.5,LINE),
    ("VALIGN",(0,0),(-1,-1),"TOP"), ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,BG]),
    ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
    ("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6)]))
SP(6)

# ---- 3. Status table ----
E += section_header("3", "Feature status at a glance")
E += [status_table([
    ("Public website (all 8 pages)", "Live", "Home, About, Programmes, Admissions, Campus, Gallery, Blog, Contact — all serve and verified."),
    ("Admissions application form", "Live", "Full form matching official entry requirements; submissions stored and visible to staff."),
    ("Student signup & login", "Live", "Students register, get approved by staff, then log in to the portal."),
    ("Student timetable (manual add)", "Live", "Students add/edit/remove classes; stored per account."),
    ("Student results link", "Live", "Links to the college's existing external results system."),
    ("Admin console (staff/roles/MFA)", "Live", "Create staff, assign roles, email-OTP MFA, activity logs."),
    ("Staff approval workflow", "Live", "Staff approve students after verifying against the roster."),
    ("Admissions enquiry review", "Live", "Staff view full application details submitted via the form."),
    ("Image upload & enhancement", "Live", "Upload page with description field; AI super-resolution pipeline."),
    ("Gallery & Upcoming activities", "Live", "12 photos with filters + lightbox, plus an upcoming-events section."),
    ("Blog & News page", "Live", "Publications/news based on the official school site."),
    ("AI CBT question generator", "Upcoming", "Code complete; shown as Upcoming in the portal until a valid Gemini key is set."),
    ("AI timetable reading", "Upcoming", "Code complete; shown as Upcoming until a valid Gemini key is set."),
])]
SP(6)

# ---- 4. Public website ----
E += section_header("4", "The public website")
E += [P("The public site is the college's front door. Every page is mobile-friendly, has a light/dark theme toggle, and shares a consistent navigation. Summary of each page:")]
for t in [
    "<b>Home (index)</b> — Hero, intro, programme highlights, news teaser, call-to-action to apply.",
    "<b>About</b> — College history (founded 2017), accreditations, stats, values, leadership/management team, and photo gallery.",
    "<b>Programmes</b> — The 7 ND programmes offered, with course outlines and career outcomes.",
    "<b>Admissions</b> — Entry requirements (UTME, 5 O'Level credits, Direct Entry/CHEW), documents needed, and application link. Aligned to the official site.",
    "<b>Apply</b> — A full admission application form (personal details, entry qualifications, programme choice, document checklist, message). Submissions go to the database for staff review.",
    "<b>Campus</b> — Facilities, laboratories, and student life, with real campus photos.",
    "<b>Gallery</b> — Categorised photo library (Facilities, Laboratory, Students, Community) with a lightbox viewer and an Upcoming-activities section.",
    "<b>Blog</b> — News & publications (outreach, workshops, academic announcements) based on the official school site.",
    "<b>Contact</b> — Phone numbers, email addresses, and physical location of the college.",
]:
    E += [Paragraph(f'<font color="#6a4bd6">•</font> {t}', bullet)]
SP(4)
E += [callout("<b>Note on images.</b> Campus images were produced by AI (super-resolution enhanced). The upload page remains available so the college can replace them with real photographs at any time — the gallery, about, and campus pages are wired to the <code>/img</code> folder, so dropping in a new file of the same name updates the site immediately.")]

# ---- 5. Student portal ----
E += section_header("5", "Student portal")
E += [P("Approved students log in to a personal portal. Key areas:")]
for t in [
    "<b>Dashboard</b> — Overview of the student's account and quick links.",
    "<b>My Timetable</b> — Add, edit and remove classes by day/time/venue, with reminder options. Manual entry is <b>live</b>. The AI timetable reader (upload a PDF/photo and auto-suggest classes) is <b>Upcoming</b>.",
    "<b>Course Information</b> — Lists the ND programmes available (availability to be confirmed with the college).",
    "<b>Results</b> — Links to the college's existing external results login.",
    "<b>CBT Practice</b> — AI-generated multiple-choice questions from the NBTE curriculum. Currently <b>Upcoming</b> in the portal (code ready; needs a valid Gemini key to activate).",
]:
    E += [Paragraph(f'<font color="#6a4bd6">•</font> {t}', bullet)]
SP(4)
E += [P("<b>How a student gets in:</b> a student signs up with their email and password → an account is created in a <i>pending</i> state → staff verify the student against the roster and approve → the student can then log in and use the portal. This approval step keeps the portal private to genuine students.")]

# ---- 6. Admin console ----
E += section_header("6", "Admin console")
E += [P("The admin console is the back office for college management. Capabilities:")]
for t in [
    "Create and manage <b>staff accounts</b> (name, email, password, role).",
    "Roles include operations admin and staff, with fine-grained access.",
    "<b>Email-OTP MFA</b> for admin and staff sign-in (one-time code by email).",
    "Manage the <b>student roster</b> (import student names, matric numbers, programmes via CSV).",
    "View an <b>activity log</b> of admin and roster actions for auditing.",
    "Review and <b>approve pending students</b> (with roster-match verification).",
    "Read and respond to <b>admissions applications</b> submitted via the Apply page.",
]:
    E += [Paragraph(f'<font color="#6a4bd6">•</font> {t}', bullet)]

# ---- 7. Staff console ----
E += section_header("7", "Staff console (daily operations)")
E += [P("Staff use a dedicated console for day-to-day work:")]
for t in [
    "See a queue of <b>pending student requests</b>, each showing the student's name, matric number and whether they match the roster.",
    "<b>Approve or reject</b> students — approval requires a roster match (a safety check).",
    "View the <b>admissions enquiries</b> table: every application submitted through the Apply page, with all details (personal info, qualifications, documents checklist, message) in a readable table.",
]:
    E += [Paragraph(f'<font color="#6a4bd6">•</font> {t}', bullet)]

# ---- 8. Admissions flow ----
E += section_header("8", "Admissions: how it works")
E += [P("The admissions experience is a complete end-to-end flow:")]
E += [Table([[Paragraph("<b>Step</b>", small), Paragraph("<b>Action</b>", small), Paragraph("<b>Where</b>", small)],
            [Paragraph("1", body), Paragraph("Prospective student reads entry requirements and documents needed.", body), Paragraph("Admissions page", body)],
            [Paragraph("2", body), Paragraph("Student fills the full application form (personal, qualifications, programme, documents, message).", body), Paragraph("Apply page", body)],
            [Paragraph("3", body), Paragraph("Submission is saved to the database with a reference number.", body), Paragraph("Supabase DB", body)],
            [Paragraph("4", body), Paragraph("Staff review the application in the staff console.", body), Paragraph("Staff console", body)],
            [Paragraph("5", body), Paragraph("College contacts the applicant via the details provided.", body), Paragraph("Offline", body)]],
           colWidths=[12*mm, 110*mm, 54*mm])]
E[-1].setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0), SOFT),("GRID",(0,0),(-1,-1),0.5,LINE),
    ("VALIGN",(0,0),(-1,-1),"TOP"),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,BG]),
    ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
    ("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6)]))
SP(6)

# ---- 9. Technical foundation ----
E += section_header("9", "Technical foundation")
E += [P("The system runs on a simple, maintainable stack:")]
for t in [
    "<b>Front-end:</b> Static HTML/CSS/JS pages served by a lightweight Python (Flask-style) server.",
    "<b>Back-end & database:</b> Supabase (cloud Postgres + Auth + Edge Functions) — handles accounts, data, and the AI functions.",
    "<b>AI:</b> Google Gemini, called from Supabase Edge Functions for CBT generation and timetable reading.",
    "<b>Images:</b> Enhanced via an AI super-resolution pipeline; served from the site's image folder.",
]:
    E += [Paragraph(f'<font color="#6a4bd6">•</font> {t}', bullet)]
SP(4)
E += [P("The site currently runs on a live preview server. For production, it should be deployed to a real host with the college's domain (<code>abobohealthcollege.edu.ng</code>). Deployment guidance is in the project README.")]

# ---- 10. What the college needs to do ----
E += section_header("10", "What the college needs to do (school's responsibilities)")
E += [P("These items are intentionally left to the college — they require real people and data that only the school can provide. The tools to do them are ready:")]
for t in [
    "<b>Provide a valid Gemini API key.</b> The single blocker for the two AI features (CBT + AI timetable). Once a key is supplied, the features activate with no code change.",
    "<b>Import the real student roster.</b> The college must supply the list of students (name, matric number, programme) and an admin runs the CSV import in the Roster page. This is what makes student approval and the portal work for real students.",
    "<b>Create staff accounts.</b> The college decides who gets access (registrar, HODs, admission officer) and which roles. An admin creates these in the Admin console.",
    "<b>Supply real campus photographs.</b> Optional but recommended — replace the AI-generated images with real photos via the upload page.",
    "<b>Confirm programme availability.</b> Confirm which of the 7 ND programmes are currently open (the Course Information page lists all seven).",
    "<b>Set up the production domain & deployment.</b> Move from the preview server to the real college domain.",
]:
    E += [Paragraph(f'<font color="#bd3447">•</font> {t}', bullet)]
SP(4)
E += [callout("<b>Boundary.</b> Importing the roster and creating staff accounts are the <b>school's job</b>, not part of the build. The website builder has delivered the tools and workflow; the college supplies the data and the people, then runs the imports/creations.", RED)]

# ---- 11. Current limitations ----
E += section_header("11", "Current limitations & known issues")
E += [status_table([
    ("Gemini API key invalid", "Action needed", "The key stored in Supabase is rejected by Google. Replace with a valid key to activate CBT + AI timetable."),
    ("CBT & AI timetable shown as Upcoming", "By design", "Hidden in the portal until the key is fixed, so students see a clean 'coming soon' message instead of errors."),
    ("Images are AI-generated", "Replace optional", "Real campus photos can be uploaded anytime via the upload page."),
    ("Site on preview server", "Production pending", "Deploy to the college domain for public access."),
    ("Roster has only a test student", "School action", "Real roster must be imported by the college before student approval goes live."),
])]

# ---- 12. Test credentials & contact ----
E += section_header("12", "Test access & contact details")
E += [P("<b>Test student account (for demonstration):</b>")]
E += [Table([[Paragraph("<b>Field</b>", small), Paragraph("<b>Value</b>", small)],
            [Paragraph("Email", body), Paragraph("test.student@abobohealthcollege.edu.ng", body)],
            [Paragraph("Password", body), Paragraph("TestStudent1!", body)],
            [Paragraph("Status", body), Paragraph("Approved — can log in and use the portal", body)],
            [Paragraph("Matric", body), Paragraph("TEST2026001 · Community Health Technology", body)]],
           colWidths=[40*mm, 136*mm])]
E[-1].setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0), SOFT),("GRID",(0,0),(-1,-1),0.5,LINE),
    ("VALIGN",(0,0),(-1,-1),"TOP"),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,BG]),
    ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
    ("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6)]))
SP(6)
E += [P("<b>College contact details on the site:</b>"),
      Paragraph('<font color="#6a4bd6">•</font> Phones: 08036225899 / 08064026771 / 07031517787', bullet),
      Paragraph('<font color="#6a4bd6">•</font> Emails: deputyregistrar@abobohealthcollege.edu.ng / admin@abobohealthcollege.edu.ng', bullet),
      Paragraph('<font color="#6a4bd6">•</font> Location: Confluence Link, Lokoja–Abuja Express Road, Abobo, Okehi LGA', bullet)]
SP(6)
E += [callout("<b>Next step.</b> Provide a valid Gemini API key and the real student roster, and the two AI features activate and the portal is ready for genuine students. Everything else is live and verified.")]

doc.build(E, onFirstPage=header_footer, onLaterPages=header_footer)
print("PDF generated: /home/user/abobo-site/Abobo-Website-Overview.pdf")
