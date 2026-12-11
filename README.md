# Online Code Judge Platform

## Group
- Muhammad Faseh — Roll No. 54889
- Muhammad Qasim — Roll No. 59587

Repository: https://github.com/mfaseh01/Online-Code-Judge

## Project description
This is a Dockerized online code judge with role-based access for administrators,
teachers (judges), and students. It includes problem/test management, submissions,
execution in isolated containers, verdict and scoring logic, AI assessment, email
capture, and seeded demo data.

Supported languages: Python 3.12 and C++17.

## Requirements
- Docker Desktop or Docker Engine
- Docker Compose v2

No host Python installation is required.

## Start from a fresh clone
```powershell
git clone https://github.com/mfaseh01/Online-Code-Judge.git
cd Online-Code-Judge
Copy-Item .env.example .env
docker compose up --build
```

Open:
- Web app: http://localhost:5000
- Admin login: http://localhost:5000/admin/login
- Mailpit: http://localhost:8025
- Health: http://localhost:5000/health

The web container creates the database schema and runs the idempotent seed
automatically. To run the migration/seed commands explicitly:

```powershell
docker compose exec web python migrate.py
docker compose exec web python -m seed
docker compose exec web python -m seed
```

The seed can be run repeatedly without creating duplicate accounts, problems,
tests, or submissions.

## Seeded demo accounts
All passwords are also listed in `.env.example`.

| Role | Email | Password |
|---|---|---|
| Admin | admin@example.com | Admin@123 |
| Judge | judge1@example.com | Judge@123 |
| Judge | judge2@example.com | Judge@123 |
| Student | student1@example.com | Student@123 |

Ready test access code: `DEMO2026`

## Test command
Run all tests in the container:

```powershell
docker compose exec web pytest -q | Tee-Object test-output.txt
```

Docker runner tests run additional sandbox cases when Docker is available.

## Compose services
- `web`: Flask application
- `db`: PostgreSQL
- `redis`: submission queue
- `worker`: queue worker
- `runner`: sandbox support service
- `mailpit`: email catcher

## Security and submission privacy
Hidden test input and expected output are never included in student submission
responses or solve-page templates. The AI prompt receives the public statement and
source code only. Runs execute in a network-disabled fresh container with read-only
root filesystem, non-root user, memory limit, process limit, timeout, and output limit.
