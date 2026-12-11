# GymFlow – Gym & Fitness Club Management SaaS

A multi-tenant SaaS for gyms, built in Python with NiceGUI (Tailwind-style UI and CSS animations) and SQLite.

## Features
- Role-based login: Super Admin (`/super-admin`) and Gym Owner (`/gym-dashboard`)
- Tenant isolation: every gym record carries `gym_id`, and every query is filtered by it
- Gym management: add, edit, delete, search, activate, suspend, +30 days, reset password, login as gym
- SaaS billing tracker with WhatsApp reminders and manual payment recording
- Global announcements (General, Update, Maintenance, Important) shown on gym dashboards
- Member management with plan-based due dates and a per-gym member limit
- Fee collection with unique receipt numbers, duplicate-click protection, and WhatsApp receipts
- Attendance with duplicate-daily-check-in prevention and date search
- Suspended or expired gyms see a lock screen with a Contact Support option
- Light and dark mode, responsive layout, data persisted in SQLite

## Installation
1. Install Python 3.10 or newer.
2. Create and activate a virtual environment (optional but recommended).
3. Install the dependencies:
   `pip install -r requirements.txt`
4. Run the app:
   `python main.py`
5. Open `http://localhost:8080`

On first run, `gymflow.db` is created and seeded with sample data.

## Demo accounts
| Role | Username | Password |
|---|---|---|
| Super Admin | admin | admin123 |
| Gym Owner (FitZone, Karachi) | fitzone | gym123 |
| Gym Owner (Elite, Lahore) | elite | gym123 |
| Gym Owner (PowerHouse, Hyderabad) | powerhouse | gym123 |

**Change these default credentials before production use.** Set a strong `STORAGE_SECRET` environment variable and replace the default in `main.py`.

## Project structure
- `main.py` – entry point, page routes, theme
- `database.py` – SQLite schema, seeding, and all data access
- `auth.py` – password hashing, login, role guards, session helpers
- `components.py` – reusable UI pieces (KPI cards, badges, layout, toasts)
- `super_admin.py` – platform dashboard, gyms, billing, announcements
- `gym_portal.py` – gym owner dashboard and tabs
- `members.py` – member CRUD, search, filters, profile
- `payments.py` – fee collection, receipts, payment history
- `attendance.py` – check-ins, log, date search
- `subscriptions.py` – SaaS subscription logic and WhatsApp reminder text
- `styles.css` – theme, animations, and shared styling
- `README.md`, `requirements.txt`

## Running the static preview
The `index.html` file in the project root is a self-contained demo mirror of the screens. It uses localStorage and runs without Python. The full, persistent app is the NiceGUI version run with `python main.py`.