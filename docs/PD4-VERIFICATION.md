# PD4 verification report

Repository identified from original Git remote and confirmed public on December 8, 2026.
Default branch: main. Deployment changes are being committed using the required branch and pull-request workflow.

| Requirement | Status |
|---|---|
| DEBUG false in production | Configured; forces false in production even if DEBUG is set true |
| Secret key and database URL from environment | Configured; no private values in delivered ZIP |
| Allowed host and CSRF origin | Render hostname automatically configured; custom domain supported |
| Hosted PostgreSQL | Required in production; live DB connection still pending |
| Static files | collectstatic tested: 127 static files, 381 post-processed |
| Production WSGI | Gunicorn command supplied |
| Migrations | Local fresh migrations passed; hosted migrations pending |
| Standard account feature, core feature, hardening | 26 automated tests passed using isolated SQLite |
| Custom 404 | Automated test passed under DEBUG=False |
| Four test accounts and sample data | Local seed verified: four roles, three services and three orders; actual deployment pending |
| Profile photos | Database-backed storage, private image endpoint, upload validation; automated test passed |
| Deployment, HTTPS, incognito tests | Pending real Render service and Supabase instance |
| Public GitHub | Confirmed public; branching/PR workflow in progress |
| Updated README | Prepared; real URL and selected test password must be inserted |
| Final SRS/SDD | Pending final document with actual deployment URL; previous PD2/PD3 reports preserved |
| Google Form and uptime until grades | Pending deployment and student submission |

Production configuration checks passed except intentional HSTS preload warning (W021).
HSTS is enabled with a one-hour duration; permanent preload is not enabled for this
temporary demonstration domain. Production correctly rejects missing and SQLite database
URLs. No hosted database or production browser was tested. The local code uses tested
Django 5.2 LTS with Python 3.12; the uploaded requirements had Django 6.1.3.

Test command: python manage.py test
Result: Ran 26 tests, OK. No Django system check issues in local test configuration.
Migrations: python manage.py makemigrations --check --dry-run reported no changes.
Seed command tested twice: initial creation successful, second invocation made no changes.
