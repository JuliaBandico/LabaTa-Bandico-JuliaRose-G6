# LabaTa-Bandico-JuliaRose-G6

LabaTa is a Django-based multi-shop laundry order and service management web application supporting Customers, Counter Staff, Shop Owners, and Platform Administrators.

## Setup

1. Create and activate a virtual environment, then install dependencies:

```bash
pip install -r requirements.txt
```

2. Create a `.env` file in the project root (never commit `.env`):

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
DATABASE_URL=postgresql://user:password@host:5432/dbname
```

*(If `DATABASE_URL` is omitted locally, Django falls back to `db.sqlite3`.)*

3. Apply migrations and run the development server:

```bash
python manage.py migrate
python manage.py runserver
```

## Running Automated Tests

Run the full Django test suite (standard account features + core laundry order & service hardening tests):

```bash
python manage.py test
```

Run tests with verbose output:

```bash
python manage.py test -v 2
```

### Local PD3 demonstration accounts

Use a fresh, empty SQLite database with no DATABASE_URL configured, never the
production database. Set a unique SECRET_KEY in .env, DEBUG=False and
ALLOWED_HOSTS=127.0.0.1,localhost. After migrating, run:

```bash
python manage.py shell < scripts/seed_pd3_demo.py
python manage.py runserver
```

Demo-only usernames: pd3_admin, pd3_owner, pd3_staff, pd3_customer, and
pd3_other_customer. Password for each: Demo-PD3-Only!927. Never deploy these
accounts publicly. The script refuses to run if users already exist.

Tests use isolated SQLite by default; set TEST_DATABASE_URL to a disposable
PostgreSQL test database configuration to check PostgreSQL compatibility.
Do not point it at production. Before applying the new constraints to an
existing database, audit historical orders for invalid prices, quantities,
status and payments; correct discrepancies with authorized data review.
Production media must be served by the deployment's configured media storage,
not Django's DEBUG-only file server.
