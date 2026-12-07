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
