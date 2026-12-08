# LabaTa • Multi-Shop Laundry Order & Service Management System

A full-stack Django web application designed to manage laundry shops, customer accounts, service pricing, cash payments, and order tracking from drop-off to pickup.

Built with **Django** (backend and responsive Django templates) and **PostgreSQL / Supabase** for hosted data.

Developed by **Julia Rose L. Bandico (G6)** for Project Development.

- **Live Deployment (Render)**: https://labata.onrender.com
- **GitHub Repository**: https://github.com/JuliaBandico/LabaTa-Bandico-JuliaRose-G6

---

## 🚀 Project Development 4 — Production Deployment & Final SRS/SDD

LabaTa is configured for Render deployment from the `main` branch with a hosted Supabase PostgreSQL database.

- **Production WSGI & Static Files**: Gunicorn, WhiteNoise compressed static storage, and `collectstatic`.
- **Production Security**: `DEBUG=False`, private environment variables for `SECRET_KEY` and `DATABASE_URL`, automatic Render hostname configuration for allowed hosts and CSRF trusted origins, HTTPS redirects, secure cookies, HSTS, and custom 404/500 pages.
- **Persistent Media**: Uploaded profile images are stored in PostgreSQL rather than Render's temporary filesystem.
- **Consistent Interface**: Shared dark green, warm off-white, and baby blue theme across role dashboards, authentication, profiles, order management, services, and error pages.

### Deployment Steps Followed

1. Prepared production settings, requirements, `build.sh`, persistent media storage and the optional demo seeding command on `deploy/production-settings`; merged through develop (PR #13) and main (PR #14).
2. Created a hosted Supabase PostgreSQL database and selected the Session pooler URI (port 5432).
3. Connected the public GitHub repository to a free Python web service on Render using the `main` branch.
4. Configured private environment variables and the build command `bash build.sh`.
5. Set the start command to:
   ```bash
   gunicorn core.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
   ```
6. Render installed dependencies, collected static assets and applied migrations. Demo seeding was disabled after it detected a nonempty database; deployment then proceeded successfully.
7. Released the shared interface theme through PR #15 and PR #16. Confirm the latest live build and test all roles in a private browser before submission.

| Render environment variable | Value |
| :--- | :--- |
| `DJANGO_ENV` | production |
| `DEBUG` | False |
| `SECRET_KEY` | Private unique random key |
| `DATABASE_URL` | Private Supabase PostgreSQL Session pooler URI |
| `SEED_DEMO` | false for the existing database |
| `DEMO_PASSWORD` | Test-only password, only if intentional first-time seeding is needed |
| `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` | Render hostname automatically configured; add custom domains only when applicable |

Disable the Supabase Data API for a Django-only deployment or restrict its exposed tables to prevent unauthorized API access. Never commit production secrets. Free hosting may sleep; keep the project available until final grades are released.

---

## 🧺 Project Development 2 — Core Feature: Laundry Order & Service Management (Vertical Slice)

- **Database Layer**: Django models and migrations for shops, profiles, services, orders and order items.
- **Backend Layer**: Django forms and views for order management, price calculations, cash/change, status transitions, shop isolation and role permissions.
- **Frontend Layer**: Responsive templates for order lists, receipts/details, order forms, deletion confirmation, services and dashboards.

### Core Feature Capabilities

| Feature | Platform Administrator | Shop Owner | Counter Staff | Customer |
| :--- | :--- | :--- | :--- | :--- |
| Create | Shops and owner accounts | Staff accounts, services and orders | Laundry orders | Register account |
| Read | Shop overview | Own shop orders, customers, staff and services | Own shop orders | Own orders and claim codes |
| Update | Shop activation | Services, eligible orders and member activation | Eligible orders, payment and status | Own profile |
| Delete | — | Order deletion with confirmation | — | — |

### Key Business Rules & Security

1. Role-based access controls and shop ownership restrict access to authorized records.
2. Customers can view only their own laundry orders.
3. Order edits and cancellation are restricted by order status.
4. Quantities, service prices, cash payments and duplicate services are validated server-side.
5. Order items preserve price snapshots; totals and change are computed by the backend.
6. Mutating actions require appropriate permissions and CSRF-protected requests.

---

## 👤 Standard Features (Project Development 1)

1. **Account Registration**: Customers register with an active laundry shop, with username/email validation.
2. **Authentication**: Login by username or email and POST-based logout using Django sessions.
3. **Role-Based Dashboards**:
   - **Platform Administrator**: Shop overview, creation and activation management.
   - **Shop Owner**: Staff, customers, services, orders and daily revenue overview.
   - **Counter Staff**: Order intake, cash/change, order tracking and pickup status.
   - **Customer**: Active orders, order history and ready-for-pickup information.
4. **Profile Management**: Edit personal information and upload profile photos with validation and privacy protection.
5. **Responsive Interface**: Consistent navigation and visual layout for every role.

---

## 🛡️ Project Development 3 — Hardening of Core & Standard Features

- **Validation**: Server-side checks for quantities, duplicate items, cash sufficiency, service prices and uploaded images.
- **Access Control**: Login requirements, role checks, customer ownership and shop isolation.
- **Request Security**: CSRF protection and POST-only status/cancellation operations.
- **Data Integrity**: Database constraints, price snapshots, recalculated order totals and protected order relationships.
- **Custom Error Pages**: 404 and 500 templates for production error responses.
- **Testing**: Regression tests cover account features, core order behavior, invalid inputs and blocked cross-role access.

---

## 🌿 Git Branching Strategy & Workflow

- `main`: Stable production branch connected to Render.
- `develop`: Integration branch.
- `feature/<task>`, `fix/<issue>`, `deploy/<task>`: Work branches created from develop and merged using pull requests.

```mermaid
gitGraph
  commit
  branch develop
  checkout develop
  branch deploy/production-settings
  checkout deploy/production-settings
  commit
  checkout develop
  merge deploy/production-settings
  checkout main
  merge develop
```

### Pull Requests

| PR | Workflow | Purpose |
| :--- | :--- | :--- |
| [#12](https://github.com/JuliaBandico/LabaTa-Bandico-JuliaRose-G6/pull/12) | develop → main | PD3 release |
| [#13](https://github.com/JuliaBandico/LabaTa-Bandico-JuliaRose-G6/pull/13) | deploy/production-settings → develop | Production configuration |
| [#14](https://github.com/JuliaBandico/LabaTa-Bandico-JuliaRose-G6/pull/14) | develop → main | PD4 deployment release |
| [#15](https://github.com/JuliaBandico/LabaTa-Bandico-JuliaRose-G6/pull/15) | fix/consistent-laundry-theme → develop | Consistent website design |
| [#16](https://github.com/JuliaBandico/LabaTa-Bandico-JuliaRose-G6/pull/16) | develop → main | Website design release |

---

## 🧪 Automated Test Suite (26 Tests)

The latest local regression run after the theme update passed all **26 tests**:

- **6 account/media tests**: Registration, login/logout, role dashboards, profile validation, custom 404 and persistent private media.
- **20 order tests**: Core order behavior, input validation, permissions, shop isolation, CSRF, database constraints and service management.

```bash
python manage.py test
```

Latest recorded result:

```text
Ran 26 tests
OK
```

Static asset collection also succeeded. Run tests locally against disposable test data, never the live Supabase database.

---

## 🔑 Test Accounts

The following credentials are provided for project evaluation using dedicated test data only.

| Role | Username | Test Password | Access Level |
| :--- | :--- | :--- | :--- |
| Platform Administrator | `Admin` | `labataadminjulia` | Shop management |
| Shop Owner | `Labandera` | `labanderaowner` | Shop operations |
| Counter Staff | `Rainera` | `rainerabandico` | Order processing |
| Customer | `Miles` | `milespassword` | Own order tracking |

Test credentials supplied by the project owner; live login verification remains required. Do not use these public credentials for personal or real business data. Rotate or disable demo accounts after grading.

---

## ⚙️ Setup & Installation Instructions

### 1. Clone the Repository

```cmd
git clone https://github.com/JuliaBandico/LabaTa-Bandico-JuliaRose-G6.git
cd LabaTa-Bandico-JuliaRose-G6
```

### 2. Create and Activate a Virtual Environment (Python 3.12)

```cmd
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

```cmd
python -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

```cmd
copy .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Edit the private `.env` file:

```env
SECRET_KEY='your-generated-secret-key'
DEBUG=True
DJANGO_ENV=development
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=
```

Leave DATABASE_URL empty to use local SQLite for development only. For hosted PostgreSQL administration, use the private Supabase URI, but do not run tests or destructive operations against live data. Production requires PostgreSQL. Keep `.env` gitignored and commit only `.env.example`.

### 5. Apply Database Migrations (Local Development)

```cmd
python manage.py migrate
```

### 6. Run Tests and Collect Static Assets

```cmd
python manage.py test
python manage.py collectstatic --noinput
```

### 7. Start the Development Server

```cmd
python manage.py runserver localhost:8000
```

Open http://localhost:8000/ using HTTP locally. Render uses HTTPS in production.

---

## 📄 Implementation & Hardening Reports & Final SRS/SDD

- [PD2 Completion Report](docs/LabaTa_Bandico_JuliaRose_G6-PD2.pdf)
- [PD3 Hardening Report](docs/LabaTa-Bandico-JuliaRose-G6-PD3.pdf)
- [PD4 Deployment Guide](docs/PD4-DEPLOYMENT.md)
- [PD4 Verification Checklist](docs/PD4-VERIFICATION.md)
- [Final SRS/SDD — PD4 (PDF)](docs/LabaTa-Bandico-JuliaRose-G6-SRS.pdf)
- [Final SRS/SDD — PD4 (DOCX)](docs/LabaTa-Bandico-JuliaRose-G6-SRS.docx)

---

## 📜 Credits

Developed by **Julia Rose L. Bandico (G6)** for **LabaTa**.
