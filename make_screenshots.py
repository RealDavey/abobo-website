#!/usr/bin/env python3
"""Capture real screenshots from the live Abobo website for the three tutorial videos.
Uses a 720x1280 (mobile portrait) viewport so shots fit vertical video.
"""
import os, time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8001"
OUT = "/home/user/abobo-site/videos/shots"
os.makedirs(OUT, exist_ok=True)
VW, VH = 720, 1280  # vertical viewport

def shot(page, name, full=False):
    path = os.path.join(OUT, name + ".png")
    page.screenshot(path=path, full_page=full)
    print(f"  shot: {name}.png")
    return path

def scroll_and_shot(page, name, steps=4):
    """Capture a tall page by scrolling and stitching is complex; instead capture viewport + full."""
    return shot(page, name, full=False)

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=2)
        page = ctx.new_page()

        # ============ STUDENT VIDEO ============
        print("== Student video shots ==")
        page.goto(f"{BASE}/portal.html", wait_until="networkidle")
        page.wait_for_timeout(800)
        shot(page, "student_01_portal_entry")

        # Switch to login tab if needed, fill test student login
        try:
            page.click("#tabLogin")
            page.wait_for_timeout(300)
            page.fill("#loginEmail", "test.student@abobohealthcollege.edu.ng")
            page.fill("#loginPassword", "TestStudent1!")
            page.click("#loginSubmit, button.btn.accent[type=submit], #loginForm button[type=submit]")
            page.wait_for_timeout(2500)
        except Exception as e:
            print("  login note:", str(e)[:80])
        shot(page, "student_02_dashboard")

        # Navigate to timetable view
        try:
            page.click('[data-view="schedule"]')
            page.wait_for_timeout(1200)
        except Exception as e:
            print("  nav note:", str(e)[:80])
        shot(page, "student_03_timetable")

        # Add a class to show the form
        try:
            page.fill("#courseName", "Community Health Practice")
            page.select_option("#day", "Monday")
            page.fill("#venue", "Lab A")
            page.wait_for_timeout(400)
        except Exception as e:
            print("  form note:", str(e)[:80])
        shot(page, "student_04_timetable_form")

        # Results view
        try:
            page.click('[data-view="results"]')
            page.wait_for_timeout(1000)
        except Exception as e:
            print("  nav note:", str(e)[:80])
        shot(page, "student_05_results")

        # CBT view
        try:
            page.click('[data-view="cbt"]')
            page.wait_for_timeout(1000)
        except Exception as e:
            print("  nav note:", str(e)[:80])
        shot(page, "student_06_cbt")

        # Course info view
        try:
            page.click('[data-view="courses"]')
            page.wait_for_timeout(1000)
        except Exception as e:
            pass
        shot(page, "student_07_courses")

        # Logout / back to entry
        try:
            page.click("#exit")
            page.wait_for_timeout(1200)
        except Exception as e:
            pass
        shot(page, "student_08_portal_entry")

        # ============ ADMIN / STAFF VIDEO ============
        print("== Admin & Staff video shots ==")
        page.goto(f"{BASE}/admin.html", wait_until="networkidle")
        page.wait_for_timeout(800)
        shot(page, "admin_01_login")

        # Admin login (admin uses olowoyeyedavid5@gmail.com / need password). Try admin login form.
        try:
            page.fill("#username", "olowoyeyedavid5@gmail.com")
            page.fill("#password", "Admin123!")
            page.click("#loginForm button[type=submit]")
            page.wait_for_timeout(2500)
        except Exception as e:
            print("  admin login note:", str(e)[:80])
        shot(page, "admin_02_dashboard")

        # Roster page
        try:
            page.goto(f"{BASE}/roster.html", wait_until="networkidle")
            page.wait_for_timeout(1000)
        except Exception as e:
            pass
        shot(page, "admin_03_roster")

        # Staff console
        try:
            page.goto(f"{BASE}/staff.html", wait_until="networkidle")
            page.wait_for_timeout(1000)
        except Exception as e:
            pass
        shot(page, "admin_04_staff_console")

        # Admissions enquiries (staff)
        try:
            page.click('[data-view="admissions"]')
            page.wait_for_timeout(1200)
        except Exception as e:
            print("  staff nav note:", str(e)[:80])
        shot(page, "admin_05_admissions")

        # Pending students (staff)
        try:
            page.click('[data-view="student"]')
            page.wait_for_timeout(1200)
        except Exception as e:
            pass
        shot(page, "admin_06_pending_students")

        # Activity / more
        try:
            page.goto(f"{BASE}/admin.html", wait_until="networkidle")
            page.wait_for_timeout(800)
            page.click('[data-view="activity"]')
            page.wait_for_timeout(1000)
        except Exception as e:
            pass
        shot(page, "admin_07_activity")

        shot(page, "admin_08_admin_entry")

        # ============ ADMISSION ASPIRANT VIDEO ============
        print("== Admission aspirant video shots ==")
        page.goto(f"{BASE}/index.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "asp_01_home")

        page.goto(f"{BASE}/admissions.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "asp_02_admissions")

        # Scroll admissions to show requirements + documents
        page.evaluate("window.scrollTo(0, document.body.scrollHeight*0.4)")
        page.wait_for_timeout(600)
        shot(page, "asp_03_admissions_docs")

        page.goto(f"{BASE}/programmes.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "asp_04_programmes")

        page.goto(f"{BASE}/apply.html", wait_until="networkidle")
        page.wait_for_timeout(1200)
        shot(page, "asp_05_apply_form")

        # Fill the apply form
        try:
            page.fill("#full_name", "Aspirant Example")
            page.fill("#email", "aspirant@example.com")
            page.fill("#phone", "08012345678")
            page.wait_for_timeout(400)
        except Exception as e:
            print("  apply fill note:", str(e)[:80])
        shot(page, "asp_06_apply_filled")

        # More of the form (scroll)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight*0.5)")
        page.wait_for_timeout(500)
        shot(page, "asp_07_apply_scroll")

        page.goto(f"{BASE}/contact.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "asp_08_contact")

        browser.close()
        print("\nAll screenshots captured in", OUT)

if __name__ == "__main__":
    main()
