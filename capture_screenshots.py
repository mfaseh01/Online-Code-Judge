from pathlib import Path
from playwright.sync_api import sync_playwright


OUT = Path("evidence")
OUT.mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})

    page.goto("http://localhost:5000/login")
    page.screenshot(path=str(OUT/"04-admin-login.png"), full_page=True)

    page.goto("http://localhost:5000/admin/login")
    page.fill("input[name=email]", "admin@example.com")
    page.fill("input[name=password]", "Admin@123")
    page.click("button")
    page.wait_for_url("**/admin")
    page.screenshot(path=str(OUT/"05-admin-dashboard.png"), full_page=True)

    page.goto("http://localhost:5000/logout")
    page.goto("http://localhost:5000/login")
    page.fill("input[name=email]", "judge1@example.com")
    page.fill("input[name=password]", "Judge@123")
    page.click("button")
    page.wait_for_url("**/teacher")
    page.screenshot(path=str(OUT/"06-create-problem.png"), full_page=True)

    page.goto("http://localhost:5000/logout")
    page.goto("http://localhost:5000/login")
    page.fill("input[name=email]", "student1@example.com")
    page.fill("input[name=password]", "Student@123")
    page.click("button")
    page.wait_for_url("**/student")
    page.screenshot(path=str(OUT/"09-student-solve.png"), full_page=True)
    page.fill("input[name=access_code]", "DEMO2026")
    page.click("button")
    page.wait_for_url("**/student/solve/**")
    page.screenshot(path=str(OUT/"09-student-solve.png"), full_page=True)

    page.goto("http://localhost:8025")
    page.wait_for_timeout(1000)
    page.screenshot(path=str(OUT/"14-mailpit.png"), full_page=True)

    browser.close()
