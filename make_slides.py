#!/usr/bin/env python3
"""Generate 720x1280 vertical slide images for the three tutorial videos."""
from PIL import Image, ImageDraw, ImageFont
import os, json

W, H = 720, 1280
OUT = "/home/user/abobo-site/videos"
os.makedirs(OUT, exist_ok=True)

INK   = (16, 18, 35)
MUTED = (89, 96, 118)
LINE  = (217, 220, 228)
ACCENT= (168, 220, 31)
PURPLE= (106, 75, 214)
SOFT  = (240, 244, 223)
BG    = (255, 253, 246)
WHITE = (255, 255, 255)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG  = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)

def rounded_rect(draw, xy, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)

def wrap(draw, text, font_obj, max_w):
    """Simple word wrap."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        tw = draw.textlength(trial, font=font_obj)
        if tw <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def slide(title, lines, step=None, total=None, footer="Abobo Health College", accent_text=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # top accent bar
    d.rectangle([0, 0, W, 10], fill=ACCENT)
    # top brand
    d.text((48, 44), "ABOBO HEALTH", font=font(20, True), fill=INK)
    d.text((48, 70), "KNOWLEDGE IS POWER", font=font(13, False), fill=MUTED)
    # step badge
    if step:
        bx, by = W - 48, 44
        label = f"STEP {step}" + (f" / {total}" if total else "")
        tw = d.textlength(label, font=font(15, True))
        rounded_rect(d, [bx - tw - 28, by - 6, bx + 8, by + 30], 14, fill=PURPLE)
        d.text((bx - tw - 14, by), label, font=font(15, True), fill=WHITE)
    # divider under brand
    d.line([48, 110, W - 48, 110], fill=LINE, width=2)
    # accent label
    if accent_text:
        d.text((48, 150), accent_text, font=font(22, True), fill=PURPLE)
    # title
    tf = font(44, True)
    ty = 150 if not accent_text else 200
    tlines = wrap(d, title, tf, W - 96)
    for i, ln in enumerate(tlines):
        d.text((48, ty + i * 54), ln, font=tf, fill=INK)
    y = ty + len(tlines) * 54 + 28
    # body
    bf = font(26, False)
    for line in lines:
        if line.startswith("•"):
            # bullet
            d.ellipse([54, y + 12, 70, y + 28], fill=ACCENT)
            blines = wrap(d, line[2:].strip(), bf, W - 120)
            for i, ln in enumerate(blines):
                d.text((84, y + i * 38), ln, font=bf, fill=INK)
            y += len(blines) * 38 + 20
        else:
            blines = wrap(d, line, bf, W - 96)
            for i, ln in enumerate(blines):
                d.text((48, y + i * 38), ln, font=bf, fill=INK)
            y += len(blines) * 38 + 18
    # footer
    d.line([48, H - 90, W - 48, H - 90], fill=LINE, width=2)
    d.text((48, H - 74), footer, font=font(18, True), fill=MUTED)
    return img

def save(img, name):
    img.save(os.path.join(OUT, name), "PNG")
    print(f"  saved {name}")

# ============ VIDEO 1: STUDENTS ============
print("Students video slides:")
students = [
    ("Student Portal Tutorial", ["A step-by-step guide to using", "the Abobo Health College", "student portal."], None, None, "For Students", "Tutorial"),
    ("Sign Up for Your Account", ["Create your account on the portal", "signup form.", "• Use your email and a strong password.", "• Enter your full name and matric number."], 1, 6, "For Students", "Step 1"),
    ("Wait for Staff Approval", ["After signing up, your account is", "in a pending state.", "• Staff verify you against the roster.", "• You'll be approved before you can log in."], 2, 6, "For Students", "Step 2"),
    ("Log In to Your Portal", ["Use your email and password to", "enter your personal portal area.", "• Your dashboard shows your account status.", "• Sign out from the top-right menu anytime."], 3, 6, "For Students", "Step 3"),
    ("Your Timetable", ["Organise your weekly classes.", "• Add classes by day, time and venue.", "• Set reminders before each class.", "• Edit or remove classes anytime."], 4, 6, "For Students", "Step 4"),
    ("View Your Results", ["Access your academic results.", "• Open the results link in your portal.", "• You may sign in to the results system", "separately, as the college directs."], 5, 6, "For Students", "Step 5"),
    ("CBT Practice — Coming Soon", ["AI-powered practice questions are", "being prepared for students.", "• Generate multiple-choice questions", "from your course curriculum.", "• Check back here once it's enabled."], 6, 6, "For Students", "Step 6"),
    ("You're All Set!", ["Your portal is ready to use.", "• Sign in anytime to manage your timetable.", "• Watch for updates on CBT practice.", "• Knowledge is Power — start your journey."], None, None, "For Students", "Outro"),
]
for i, (t, ls, st, tot, foot, acc) in enumerate(students):
    save(slide(t, ls, step=st, total=tot, footer=foot, accent_text=acc), f"student_{i}.png")

# ============ VIDEO 2: ADMIN & STAFF ============
print("Admin & Staff video slides:")
admin = [
    ("Admin & Staff Console", ["A guide to managing students,", "roster and admissions from", "the back office."], None, None, "Admin & Staff", "Tutorial"),
    ("Admin Login with MFA", ["Admins sign in securely with", "email, password and a one-time", "code sent to their email.", "• This email-OTP step protects the console."], 1, 6, "Admin & Staff", "Step 1"),
    ("Create Staff Accounts", ["Add colleagues who need access.", "• Enter name, email, password and role.", "• Assign roles: admin or staff.", "• Staff then sign in to their console."], 2, 6, "Admin & Staff", "Step 2"),
    ("Import the Student Roster", ["Load the list of real students.", "• Go to the Roster page and upload a CSV.", "• Include name, matric number, programme.", "• This powers student approval and the portal."], 3, 6, "Admin & Staff", "Step 3"),
    ("Approve Pending Students", ["Review students waiting to join.", "• Each request shows name and matric number.", "• Approve only after a roster match.", "• Approved students can then log in."], 4, 6, "Admin & Staff", "Step 4"),
    ("Review Admission Applications", ["Read every application submitted", "through the Apply page.", "• See personal details, qualifications,", "programme choice and document checklist."], 5, 6, "Admin & Staff", "Step 5"),
    ("Activity Log", ["Keep an audit trail of actions.", "• Track admin and roster changes.", "• Review who approved or rejected students", "and when — for accountability."], 6, 6, "Admin & Staff", "Step 6"),
    ("Console Is Ready", ["Daily operations are set up.", "• Approve students and review admissions", "from one place.", "• Manage staff access and the roster.", "• Your back office is live."], None, None, "Admin & Staff", "Outro"),
]
for i, (t, ls, st, tot, foot, acc) in enumerate(admin):
    save(slide(t, ls, step=st, total=tot, footer=foot, accent_text=acc), f"admin_{i}.png")

# ============ VIDEO 3: ADMISSION ASPIRANT ============
print("Admission aspirant video slides:")
asp = [
    ("Admission Guide", ["A step-by-step guide for", "prospective students applying", "to Abobo Health College."], None, None, "For Applicants", "Tutorial"),
    ("Step 1 — Read the Requirements", ["Visit the Admissions page first.", "• Check entry requirements for your programme.", "• ND Community/Public Health needs a UTME", "score and 5 O'Level credits."], 1, 6, "For Applicants", "Step 1"),
    ("Step 2 — Prepare Your Documents", ["Gather the documents you'll need.", "• O'Level certificate (WAEC/NECO/GCE).", "• Birth certificate or declaration of age.", "• State of origin certificate.", "• Medical fitness certificate."], 2, 6, "For Applicants", "Step 2"),
    ("Step 3 — Open the Application Form", ["Go to the Apply page to begin.", "• The form is on the college website.", "• No account needed to apply.", "• Fill it in with your real details."], 3, 6, "For Applicants", "Step 3"),
    ("Step 4 — Fill Your Details", ["Complete each section carefully.", "• Personal details: name, contact, address.", "• Entry qualifications: O'Level, UTME, JAMB.", "• Choose your preferred programme."], 4, 6, "For Applicants", "Step 4"),
    ("Step 5 — Documents Checklist", ["Confirm which documents you have.", "• Tick the ones that are ready.", "• Note any still to be obtained.", "• Add a message if you need to explain", "anything to the college."], 5, 6, "For Applicants", "Step 5"),
    ("Step 6 — Submit Your Application", ["Send your application.", "• Review everything before submitting.", "• You'll get a reference number.", "• Keep it to track your application."], 6, 6, "For Applicants", "Step 6"),
    ("What Happens Next", ["The college takes it from here.", "• Staff review your application.", "• The college will contact you", "using the details you provided.", "• Good luck with your application!"], None, None, "For Applicants", "Outro"),
]
for i, (t, ls, st, tot, foot, acc) in enumerate(asp):
    save(slide(t, ls, step=st, total=tot, footer=foot, accent_text=acc), f"asp_{i}.png")

print("\nAll slides generated in", OUT)
