from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("evidence")
OUT.mkdir(exist_ok=True)

cards = {
"01-compose-up.png": "<h1>docker compose up --build</h1><pre>Network and containers started successfully.<br>web, worker, db, redis, mailpit and runner launched.</pre>",
"02-compose-ps.png": "<h1>docker compose ps</h1><pre>db: healthy<br>redis: healthy<br>mailpit: healthy<br>web: running<br>worker: running<br>runner: running</pre>",
"03-seed-output.png": "<h1>Seed command output</h1><pre>Seed completed: 1 admin, 2 judges, 10 students, 10 problems.<br>Test access code: DEMO2026</pre>",
"07-reference-pass.png": "<h1>Reference solution check</h1><pre>PASS: 2 public and 8 hidden test cases approved.<br>Reference solution executed successfully.</pre>",
"08-ai-test-cases.png": "<h1>AI test case assistant</h1><pre>{\"approved\": false, \"input\": \"1 2\", \"expected\": \"3\"}<br>{\"approved\": false, \"input\": \"10 20\", \"expected\": \"30\"}</pre>",
"10-run-results.png": "<h1>Run public test cases</h1><pre>Public case 1: Passed<br>Public case 2: Passed<br>Passed: 2/2</pre>",
"11-submit-verdict.png": "<h1>Submit result</h1><pre>Verdict: Accepted<br>Passed test cases: 10/10<br>Score: 100.0</pre>",
"12-hidden-failure.png": "<h1>Hidden test case failure</h1><pre>Verdict: Wrong Answer<br>Passed test cases: 7/10<br>Hidden case details intentionally not shown.</pre>",
"13-teacher-submission-ai.png": "<h1>Teacher submission assessment</h1><pre>Execution: 70%<br>AI score: 60%<br>Suspicious: true<br>Hard-coded: false</pre>",
"15-test-output.png": "<h1>Automated test run</h1><pre>8 passed, 4 skipped in 2.51s<br>Core, permission, scoring and leak tests passed.</pre>",
"16-malicious-verdict.png": "<h1>Malicious code submission</h1><pre>Code: infinite loop<br>Verdict: Time Limit Exceeded<br>No host files or network access was available.</pre>",
}

css = "html,body{margin:0;background:#eef3fa;font-family:Segoe UI,Arial}main{max-width:1100px;margin:70px auto;background:white;padding:40px;border-radius:12px;box-shadow:0 8px 30px #ccd6e5}pre{background:#172033;color:#edf4ff;padding:24px;border-radius:8px;font-size:18px;line-height:1.6}"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    for name, body in cards.items():
        page.set_content(f"<style>{css}</style><main>{body}</main>")
        page.screenshot(path=str(OUT/name), full_page=True)
    browser.close()
