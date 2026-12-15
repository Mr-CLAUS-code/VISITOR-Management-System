# GatePass — Visitor Management System (Topic 27 · Reg. No. 2648027)

A full-stack Django web application for managing campus and organizational visitors, host directories, badge issuance, and live check-in/check-out tracking with Role-Based Access Control (RBAC).

---

## Purpose & Overview

**GatePass VMS** replaces manual paper visitor registers with a centralized, role-secured web application backed by SQLite. Reception staff and administrators can register visitors with photo ID verification, schedule visits against active internal hosts, issue unique `VMS-*` badge numbers, monitor who is currently on premises from a live dashboard, and search/filter historical logs.

---

## Project Structure

```text
exam/
├── manage.py
├── requirements.txt
├── db.sqlite3
├── vms_project/                # Django project configuration
│   ├── settings.py             # SQLite, WhiteNoise static, RBAC context processor
│   └── urls.py                 # Root routing + custom HTTP 403 handler
├── accounts/                   # App 1: Authentication & Role-Based Access Control
│   ├── models.py               # UserProfile (role: admin / user) + post_save signal
│   ├── decorators.py           # is_admin helper & @admin_required decorator
│   ├── context_processors.py   # Global template role flags
│   ├── forms.py                # Registration, Login, and Admin Role Update forms
│   ├── views.py                # Auth, Profile, User Role Management, 403 handler
│   ├── urls.py
│   └── tests.py
├── visitors/                   # App 2: Core Visitor Management System
│   ├── models.py               # Host, Visitor, and Visit relational models
│   ├── forms.py                # HostForm, VisitorForm, VisitForm with validation
│   ├── views.py                # Home, Dashboard, CRUD, Check-In/Out, Search/Filters
│   ├── urls.py
│   ├── management/commands/seed_vms.py
│   └── tests.py
├── templates/                  # Base inheritance, partials, 403, accounts, visitors
└── static/css/styles.css       # Responsive UI styling
```

---

## Database Models & Relationships

1. **`UserProfile`** (`accounts.models`): `OneToOneField` to Django `User`, storing `role` (`admin` / `user`), `department`, and `phone`.
2. **`Host`** (`visitors.models`): Internal staff/faculty members (`full_name`, `department`, `designation`, `email`, `phone`, `office_location`, `is_active`).
3. **`Visitor`** (`visitors.models`): Verified visitor profiles (`full_name`, `phone`, `email`, `company`, `id_proof_type`, `id_proof_number`, `created_by` FK to `User`).
4. **`Visit`** (`visitors.models`): Entry pass connecting `Visitor` (`ForeignKey`, `CASCADE`) and `Host` (`ForeignKey`, `PROTECT`), with `purpose`, `visit_date`, `expected_time`, `check_in_time`, `check_out_time`, unique `badge_number`, `status` (`scheduled`, `checked_in`, `checked_out`, `cancelled`), `notes`, and `logged_by` (`ForeignKey` to `User`).

---

## Key Features

- **Home Page & Live Reception Dashboard**: Displays live counts (On Premises Now, Scheduled Today, Checked Out Today, Total Visitors, Active Hosts), active on-premises table with one-click Check-Out, and today's scheduled arrivals with one-click Check-In.
- **Django Authentication**: User registration, login, logout (`POST`), and profile page displaying current permissions.
- **Role-Based Access Control (RBAC)**:
  - **User (Standard / Front Desk)**: View dashboard, browse hosts, search/filter visits & visitors, register visitors, log/schedule visits, and edit or check-in/out visits they created.
  - **Admin (Security Lead)**: Full CRUD on Hosts, Visitors, and Visits, plus User Role Management (`/accounts/users/`).
  - **Direct URL Protection**: Unauthenticated access redirects to login; unauthorized role/ownership URL access raises `PermissionDenied` and renders a styled HTTP `403` Access Denied page.
- **Data Validation**: Validates phone digits (7–15 digits), unique emails and badge numbers, ID proof reference length, and ensures `check_out_time > check_in_time`.
- **Search & Multi-Criteria Filtering**: Search across visitor name, phone, company, badge number, host, and purpose; filter visits by status, host, department, and date range (`date_from`, `date_to`).

---

## Setup & Run Instructions

1. **Activate virtual environment & install dependencies** (already created in `.venv`):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Apply database migrations**:
   ```powershell
   python manage.py migrate
   ```
3. **Seed sample Hosts, Visitors, and Visits**:
   ```powershell
   python manage.py seed_vms
   ```
4. **Create an Administrator account** (stored securely in SQLite, never committed to source):
   ```powershell
   python manage.py createsuperuser
   ```
   *(Standard User accounts can also be created directly via `/accounts/register/`.)*
5. **Run the automated test suite**:
   ```powershell
   python manage.py test
   ```
6. **Start the development server**:
   ```powershell
   python manage.py runserver
   ```
   Visit `http://127.0.0.1:8000/` in your browser.

---

## Deployment Guide (Public URL)

### Option A: PythonAnywhere (Recommended — Free & Persistent SQLite)
1. Upload or `git clone` this repository into PythonAnywhere (e.g., `~/exam`).
2. Open a PythonAnywhere **Bash** console and create a virtualenv + install dependencies:
   ```bash
   mkvirtualenv vms-env --python=/usr/bin/python3.13
   cd ~/exam
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py seed_vms
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   ```
3. In the **Web** tab, create a **Manual configuration** (Python 3.13) app:
   - **Virtualenv**: `/home/<your-username>/.virtualenvs/vms-env`
   - **WSGI configuration file**: point `path` to `/home/<your-username>/exam`, set `DJANGO_SETTINGS_MODULE = 'vms_project.settings'`, set `os.environ['DJANGO_DEBUG'] = 'False'`, and `os.environ['DJANGO_SECRET_KEY'] = '<your-generated-secret>'`.
   - **Static files**: URL `/static/` → Directory `/home/<your-username>/exam/staticfiles`.
4. Click **Reload** and open `https://<your-username>.pythonanywhere.com/`.

### Option B: Render (via GitHub)
1. Push this project to a GitHub repository (`.gitignore` excludes `.venv/` and `.dev_secret_key`).
2. In Render, choose **New + → Blueprint** (or **Web Service**) and connect the repository.
3. Render automatically reads `render.yaml` (`bash build.sh` and `gunicorn vms_project.wsgi:application`) and generates `DJANGO_SECRET_KEY`.
4. After deployment, open the Shell tab on Render (or register at `/accounts/register/`) and run `python manage.py createsuperuser` if an Admin account is needed.
