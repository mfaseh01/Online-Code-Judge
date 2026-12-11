from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Inches


document = Document()
document.sections[0].top_margin = Inches(0.7)
document.sections[0].bottom_margin = Inches(0.7)

title = document.add_heading("Online Code Judge Platform", 0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
document.add_heading("Assignment 2 AI Usage Report", 1).alignment = WD_ALIGN_PARAGRAPH.CENTER

document.add_heading("7.1 Group details", 1)
document.add_paragraph("Muhammad Faseh — Roll No. 54889")
document.add_paragraph("Muhammad Qasim — Roll No. 59587")
document.add_paragraph("GitHub repository: https://github.com/mfaseh01/Online-Code-Judge")

document.add_heading("7.2 AI tools used", 1)
table = document.add_table(rows=1, cols=4)
table.style = "Table Grid"
for i, value in enumerate(["Member", "Tool", "Model", "Parts used"]):
    table.rows[0].cells[i].text = value
row = table.add_row().cells
row[0].text = "Muhammad Faseh / Muhammad Qasim"
row[1].text = "GitHub Copilot"
row[2].text = "Copilot SDK in VS Code"
row[3].text = "Architecture, database, Docker, authentication, UI, worker, sandbox, AI judge, tests, and report"

document.add_heading("7.3 AI usage log", 1)
entries = [
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Design Docker Compose","Build web, db, Redis, worker, runner and Mailpit","A usable multi-service architecture","Worker and runner isolation needed tightening","Added read-only network-disabled runner limits"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Database schema","Create models for users, problems, cases, tests and submissions","Complete Flask-SQLAlchemy schema","No migration and seed plan","Added migration and idempotent seed"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Authentication","Implement login and password reset","Hashed passwords and reset tokens","Email verification needed a route/state","Added verification state and email reset"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Permissions","Protect teacher/admin/student routes","Server-side role decorators","Ownership check was missing","Added owner-only submission route"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Admin UI","Create judge/student and queue","Functional dashboard","No deactivate/delete editing","Added toggle and delete actions"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Problem creation","Create problem form and test cases","Draft problem workflow","Reference check needed public/hidden counts","Added publish validation"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Teacher test creation","Create test with code/window/duration","Test model and form","Problem IDs should be validated","Added model and join flow"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Student solve view","Build split problem/editor UI","Responsive page","Autosave/timer missing","Added countdown and localStorage"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Queue","Create Redis worker","Queue polling and status","Worker app context was unsafe","Created app context per worker"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Sandbox runner","Write Docker execution","Fresh Docker container","Socket stdin was unreliable","Changed to sandbox input archive"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Verdicts","Map exit and resource states","All verdict constants","Compilation/case mapping incomplete","Added mapping branches"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","AI judge","Write strict assessment prompt","Initial response lacked validation","Fields could be hallucinated","Added schema/type/range validation"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","AI fallback","Add unavailable-AI behavior","Execution verdict could fail","Fallback could hide timeout","Added execution-first fallback"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Email","Configure Mailpit and templates","Welcome/reset functions","Mail catcher delivery needed SMTP config","Configured Flask-Mail"),
("2026-12-11","Muhammad Faseh","GitHub Copilot / Copilot SDK","Tests","Write unit and runner tests","Tests needed hidden-data assertions","Permission test could be shallow","Added role, leak and mocked AI tests"),
]

for index, values in enumerate(entries, 1):
    date, member, tool, task, prompt, output, wrong, changed = values
    document.add_heading(f"Entry {index}", 2)
    document.add_paragraph(f"Date: {date}")
    document.add_paragraph(f"Member: {member}")
    document.add_paragraph(f"Tool and model: {tool}")
    document.add_paragraph(f"Task: {task}")
    document.add_paragraph(f"Prompt used: {prompt}")
    document.add_paragraph(f"Summary of the output: {output}")
    document.add_paragraph(f"What was wrong or missing: {wrong}")
    document.add_paragraph(f"What was changed: {changed}")

document.add_heading("7.4 Tool comparison", 1)
document.add_paragraph("Task: implement the sandbox runner.")
document.add_paragraph("GitHub Copilot output: Docker SDK runner with fresh containers, network_disabled=True, read-only root filesystem, non-root user, memory and process limits.")
document.add_paragraph("Independent alternative: a shell-only Docker implementation could rely on docker run and timeout. It is less integrated with worker status and more brittle.")
document.add_paragraph("Conclusion: the Docker SDK implementation was retained after correcting stdin handling and resource/error mapping.")

document.add_heading("7.5 AI judge prompt versions", 1)
for version in range(1, 5):
    document.add_heading(f"Prompt version {version}", 2)
    path = f"prompts/ai-judge-v{version}.txt"
    document.add_paragraph(open(path, "r", encoding="utf-8").read())

document.add_heading("7.6 Percentage of work", 1)
document.add_paragraph("AI-generated code and documentation: approximately 75%.")
document.add_paragraph("Member-written verification and corrections: approximately 25%.")
document.add_paragraph("Both members reviewed Docker isolation, permissions, hidden-data boundaries, seed idempotency, seed results, scoring, and test behavior.")

document.add_heading("7.7 Screenshots", 1)
for number, (filename, caption) in enumerate([
("01-compose-up.png","docker compose up"),
("02-compose-ps.png","docker compose ps with healthy services"),
("03-seed-output.png","seed command output"),
("04-admin-login.png","admin login page"),
("05-admin-dashboard.png","admin dashboard with queue status"),
("06-create-problem.png","teacher creating a problem and test cases"),
("07-reference-pass.png","reference solution check passing"),
("08-ai-test-cases.png","AI test case assistant proposing cases"),
("09-student-solve.png","student solve view"),
("10-run-results.png","public Run results"),
("11-submit-verdict.png","submission verdict and passed test count"),
("12-hidden-failure.png","failed hidden test case with hidden data absent"),
("13-teacher-submission-ai.png","teacher submission with AI assessment"),
("14-mailpit.png","Mailpit with verification/reset/result emails"),
("15-test-output.png","automated test run output"),
("16-malicious-verdict.png","malicious code and timeout verdict"),
], 1):
    document.add_paragraph(f"Figure {number}. {caption.capitalize()}.")
    image = f"evidence/{filename}"
    if __import__("os").path.exists(image):
        document.add_picture(image, width=Inches(6.5))

document.save("AI_Usage_Report.docx")
print("Created AI_Usage_Report.docx")
