#!/usr/bin/env python3
"""Capture real screenshots for the general website tour video.
720x1280 mobile-portrait viewport so shots fit vertical video.
"""
import os
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8001"
OUT = "/home/user/abobo-site/videos/shots"
os.makedirs(OUT, exist_ok=True)
VW, VH = 720, 1280

def shot(page, name, scroll=None):
    if scroll is not None:
        page.evaluate(f"window.scrollTo(0, document.body.scrollHeight*{scroll})")
        page.wait_for_timeout(600)
    path = os.path.join(OUT, name + ".png")
    page.screenshot(path=path, full_page=False)
    print(f"  shot: {name}.png")
    return path

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=2)
        page = ctx.new_page()

        print("== General tour shots ==")
        page.goto(f"{BASE}/index.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "tour_01_home")

        page.goto(f"{BASE}/about.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "tour_02_about")

        page.goto(f"{BASE}/programmes.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "tour_03_programmes")

        page.goto(f"{BASE}/admissions.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "tour_04_admissions")
        shot(page, "tour_05_admissions_docs", scroll=0.45)

        page.goto(f"{BASE}/apply.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "tour_06_apply")

        page.goto(f"{BASE}/gallery.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "tour_07_gallery")

        page.goto(f"{BASE}/blog.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "tour_08_blog")

        page.goto(f"{BASE}/contact.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "tour_09_contact")

        page.goto(f"{BASE}/portal.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot(page, "tour_10_portal")

        browser.close()
        print("\nTour screenshots captured in", OUT)

if __name__ == "__main__":
    main()
