# PD4 deployment walkthrough

## 1. Add the changes to your existing GitHub history

The ZIP is a clean source snapshot, intentionally excluding .git, .env, SQLite,
uploaded media and generated files. Do not create a new repository or replace your
existing .git folder. Save/commit any work already in your local clone first.

In your existing local clone, open the VS Code terminal:

    git status
    git fetch origin
    git switch develop
    git pull --ff-only origin develop
    git switch -c deploy/production-settings

Extract the corrected ZIP in a different folder. Copy its project contents into your
existing clone (merge folders; overwrite corresponding source files), keeping the
existing .git folder and local .env. Do not delete any files just because they are absent
from the ZIP. Do not copy a local database or media to GitHub. The included PD2/PD3 PDFs
are the uploaded versions, so inspect any report changes before staging.

    git status
    git diff
    git add .gitignore .env.example .python-version requirements.txt build.sh core/settings.py accounts/models.py accounts/forms.py accounts/views.py accounts/urls.py accounts/tests.py accounts/storage.py accounts/migrations/0005_storedmedia.py accounts/management README.md docs/PD4-DEPLOYMENT.md docs/PD4-VERIFICATION.md
    git diff --cached --stat
    git commit -m "Prepare LabaTa production deployment on Render and Supabase"
    git push -u origin deploy/production-settings

On GitHub: open Pull Requests > New pull request; base develop, compare
deploy/production-settings. Review and merge. Then open another PR with base main,
compare develop. Merge. Verify main has the changes. If develop is missing locally,
use git switch -c develop --track origin/develop instead. Follow repository settings
to make it public only after checking for secrets and private data. The supplied ZIP
contained a local .env and SQLite database (neither was tracked in the archived Git
history). Keep them private. Rotate any credential previously exposed.

## 2. Supabase

Go to https://supabase.com/dashboard, create a project for synthetic demo data only,
set a unique database password, and wait for provisioning. Open Connect and choose
Session pooler, port 5432 (IPv4 compatible). Copy the connection URI exactly; replace
the password placeholder with your database password, percent-encoding any reserved
URI characters. Add sslmode=require if absent. Do not paste the URI into README or chat.
Disable Data API in project settings if available, since the Django app uses SQL directly;
otherwise lock down exposed tables and anonymous/authenticated roles. Keep the DB available
until grades are released. Never use real customer data in the demo.

## 3. Render

Go to https://dashboard.render.com, New > Web Service, connect GitHub and authorize
the existing repository. Choose Python, main branch, free instance, root directory
blank (manage.py is at the repository root). Name is your choice; it determines the
real service domain, which must not be guessed.

Build command:

    bash build.sh

Start command:

    gunicorn core.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120

Generate a fresh SECRET_KEY in your local Python environment:

    python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

Enter in Render Environment: DJANGO_ENV=production, DEBUG=False, SECRET_KEY=the
generated key, DATABASE_URL=actual Supabase URI, SEED_DEMO=true, DEMO_PASSWORD=your
chosen strong unique demo password (at least 12 characters recommended). Render
provides RENDER_EXTERNAL_HOSTNAME, automatically allowed and trusted for HTTPS.
For a custom domain, set ALLOWED_HOSTS to hostname only and CSRF_TRUSTED_ORIGINS
to https:// followed by that hostname. Set health check path /accounts/login/ if desired.

Deploy; check logs for installed packages, static collection, all migrations and demo seed.
After successful seeding, set SEED_DEMO=false and remove DEMO_PASSWORD. Redeploy as
necessary. On future builds the migrations are applied again safely.

Troubleshooting: DB connection timeout: confirm Session pooler URI and port 5432,
region/host, password encoding, project active, SSL enabled. DisallowedHost: check
actual hostname. CSRF 403: check actual HTTPS origin and Render proxy config. Missing static
assets: inspect collectstatic log; use exact build command. If demo seeding refuses a populated
database, do not delete real data; use a fresh dedicated demo project.

## 4. Private-window acceptance tests

Open the real Render HTTPS link in a private window. Allow a cold start.
- Login page displays without hosting credentials; no browser TLS warning.
- Register a synthetic customer with an active shop and log in/logout.
- Login as demo_customer; verify own orders and claim codes only.
- Edit profile, upload a small real PNG and reload; after redeploy photo should remain.
- Login as demo_staff; create a paid order, reject insufficient cash, advance stages,
  check edits/cancellation restrictions and cross-shop isolation.
- Login as demo_owner; view services/staff/customers, manage a test service,
  and verify owner-only actions.
- Login as demo_admin; verify shop and owner management. Do not suspend the only demo
  shop or change test passwords immediately before grading.
- Visit /not-a-real-page/; confirm LabaTa custom 404 and no debug trace.
- Verify Django admin CSS (open /admin/login/), and check the browser developer tools
  Network tab for failed static requests.
- Use the existing automated tests as local PD3 evidence; live hosted verification
  is still required. Check Render logs for unexpected 500 responses.

## 5. Final submission

Add actual Render link and repository link to README and final SRS/SDD cover page.
Add the actual chosen demo password to the README account table (never database
password or SECRET_KEY). Mark only verified deployed features as deployed. Update the
existing SRS/SDD against actual behavior documented in the PD2/PD3 reports and source.
Export to docs/LabaTa-Bandico-JuliaRose-G6-SRS.pdf. Use another work branch from
develop (e.g. deploy/final-documentation), PR into develop, PR develop into main.
Confirm the repository is public, the final PDF is visible on main, and the site is awake.
Submit the observed Render URL and repository URL through
https://forms.gle/ojY9HUsibAmR9fp29. Do not submit placeholder URLs.
