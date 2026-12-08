# LabaTa – Bandico – Julia Rose – G6

Multi-shop laundry order and service management system (Django).

- Repository: https://github.com/JuliaBandico/LabaTa-Bandico-JuliaRose-G6
- Deployment link: **Pending actual Render deployment. Replace this line with the real HTTPS URL.**
- Deploy branch: `main`

## Features

Customers register with an active shop, sign in with username/email, edit their profile,
upload a profile photo, and view their own order history and claim codes. Counter staff
create orders, edit received orders, record cash, advance stages and cancel eligible orders.
Shop owners manage staff, customers, services and shop orders (including deletion).
Platform administrators create shops and owners and control shop activation.
PD3 checks include role and shop isolation, CSRF, input/payment validation, stage
restrictions, price snapshots, database constraints, and custom 404/500 templates.

## Test accounts (dedicated synthetic demo database only)

| Role | Username | Password |
|---|---|---|
| Platform administrator | demo_admin | Pending: use the DEMO_PASSWORD you choose |
| Shop owner | demo_owner | Same demo password |
| Counter staff | demo_staff | Same demo password |
| Customer | demo_customer | Same demo password |

Choose a unique strong **test-only** password, enter it in Render as `DEMO_PASSWORD`,
and replace the password column here with that actual test password before submission.
Never reuse an actual account password or share a database password/secret key.
Demo admin is an application role, not a Django superuser. Do not store personal or real
business data in this publicly demonstrated database. Public demo credentials allow others
to change demo records; verify or restore the demo before grading.

## Local development (not the hosted deployment)

Python 3.12; create and activate a virtual environment, then:

```bash
python -m pip install -r requirements.txt
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copy `.env.example` to `.env`, put the generated key in SECRET_KEY, then:

```bash
python manage.py migrate
python manage.py runserver
python manage.py test
```

Local SQLite is for development/test only. Production rejects SQLite and missing
DATABASE_URL. Tests must run outside production; optional TEST_DATABASE_URL must point
to a disposable PostgreSQL test database, never the hosted demo.

## Deployment instructions (Render + Supabase)

1. Create a dedicated Supabase project, choose a region, and securely save its database
   password. In Connect, copy the **Session pooler** PostgreSQL URI (port 5432).
   Replace the password placeholder with your URL-encoded database password.
   Disable the Supabase Data API for this Django-only project (or ensure its tables are
   not exposed to anonymous/authenticated API roles). Django connects directly to PostgreSQL.
2. Merge deployment branch into develop via PR, then develop into main via PR. See
   [PD4 walkthrough](docs/PD4-DEPLOYMENT.md). Make sure the existing GitHub repository is public.
3. Render Dashboard > New > Web Service > connect the existing repository.
   Runtime Python, branch main, root directory blank, instance Free.
4. Set the build command to `bash build.sh` and start command to
   `gunicorn core.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120`.
5. Add environment variables below before the first deploy. Render provides
   RENDER_EXTERNAL_HOSTNAME automatically; settings use it for ALLOWED_HOSTS and
   CSRF_TRUSTED_ORIGINS. If using a custom domain, enter it explicitly.
6. Deploy. Build installs requirements, collects static assets, applies migrations,
   and optionally seeds sample data. Profile photos are stored in PostgreSQL, not
   Render's temporary filesystem.
7. Verify the real HTTPS URL and login as all four accounts, create and advance a
   sample order, check service/account management, upload a profile photo, and open
   a nonexistent URL. When seed succeeds, change SEED_DEMO to false and remove
   DEMO_PASSWORD from Render; passwords remain hashed in PostgreSQL.
8. Update this README with the real HTTPS URL and the actual demo passwords and commands
   followed. Final SRS/SDD must be updated, exported to PDF and committed under docs/.

| Render variable | Value |
|---|---|
| DJANGO_ENV | production |
| DEBUG | False |
| SECRET_KEY | unique random key generated locally (not committed) |
| DATABASE_URL | actual Supabase Session pooler URI with SSL |
| SEED_DEMO | true for first deploy, then false |
| DEMO_PASSWORD | chosen test-only password, first deploy only |
| ALLOWED_HOSTS | optional actual custom hostname, no scheme |
| CSRF_TRUSTED_ORIGINS | optional actual custom HTTPS origin |

Production enables HTTPS redirect, secure cookies, HSTS, WhiteNoise compressed static
files, PostgreSQL SSL, and durable database-backed profile images. The sample data seed
refuses a nonempty non-demo database, does not reset existing data or passwords, and
creates four roles, three services and three orders in a dedicated empty database.
Free hosts may sleep; allow time for a cold start, keep project active until grades
are released and check Supabase project availability.

**Status:** Code prepared locally; deployment, GitHub PRs, and the final link must be
verified using the student's own accounts.

## Legacy PD3 local demonstration

The earlier local-only demo script remains at `scripts/seed_pd3_demo.py`. Use only with a fresh local SQLite database; do not run on the hosted database.
