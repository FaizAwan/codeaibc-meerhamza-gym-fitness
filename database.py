"""SQLite persistence layer for AureFit – Premium Gym Management.

Multi-tenant: every gym-scoped table carries gym_id and every gym-scoped
query takes gym_id as a required argument (tenant isolation).
Creates the schema and seeds sample data on first run.
"""
import os
import sqlite3
from datetime import date, datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "aurefit.db")

PLAN_DAYS = {"Monthly": 30, "Quarterly": 90, "Annual": 365}
GYM_PLANS = ("Basic", "Pro", "Enterprise")


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def today() -> date:
    return date.today()


def _row(r):
    return dict(r) if r else None


def _rows(rs):
    return [dict(r) for r in rs]


def init_db():
    """Create tables and seed sample data if the database is empty."""
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS super_admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS gyms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            owner_name TEXT NOT NULL,
            city TEXT NOT NULL,
            phone TEXT NOT NULL,
            plan TEXT NOT NULL DEFAULT 'Basic',
            software_fee REAL NOT NULL DEFAULT 0,
            max_members INTEGER NOT NULL DEFAULT 50,
            status TEXT NOT NULL DEFAULT 'Active',
            expiry_date TEXT NOT NULL,
            software_paid INTEGER NOT NULL DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS gym_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gym_id INTEGER NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            FOREIGN KEY (gym_id) REFERENCES gyms(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_gym_users_gym ON gym_users(gym_id);
        CREATE TABLE IF NOT EXISTS membership_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gym_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            duration_days INTEGER NOT NULL,
            fee REAL NOT NULL DEFAULT 0,
            FOREIGN KEY (gym_id) REFERENCES gyms(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gym_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            plan TEXT NOT NULL DEFAULT 'Monthly',
            fee REAL NOT NULL DEFAULT 0,
            join_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            FOREIGN KEY (gym_id) REFERENCES gyms(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_members_gym ON members(gym_id);
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gym_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            paid_on TEXT NOT NULL,
            receipt_no TEXT UNIQUE NOT NULL,
            FOREIGN KEY (gym_id) REFERENCES gyms(id) ON DELETE CASCADE,
            FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_payments_gym ON payments(gym_id);
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gym_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            day TEXT NOT NULL,
            checked_at TEXT NOT NULL,
            UNIQUE (gym_id, member_id, day),
            FOREIGN KEY (gym_id) REFERENCES gyms(id) ON DELETE CASCADE,
            FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_attendance_gym_day ON attendance(gym_id, day);
        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gym_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            paid_on TEXT NOT NULL,
            FOREIGN KEY (gym_id) REFERENCES gyms(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_subscriptions_gym ON subscriptions(gym_id);
        CREATE TABLE IF NOT EXISTS announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'General',
            enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()
    count = conn.execute("SELECT COUNT(*) FROM super_admins").fetchone()[0]
    conn.close()
    if count == 0:
        seed()


def seed():
    """Insert the super admin, three demo gyms, members, plans and payments."""
    from auth import hash_password  # local import avoids a circular import

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO super_admins (username, password_hash) VALUES (?,?)",
        ("admin", hash_password("admin123")),
    )
    t = today()
    gyms = [
        ("FitZone Fitness", "Ali Raza", "Karachi", "923001112233", "Pro", 5000, 100, 120, 1, "fitzone"),
        ("Elite Fitness Club", "Bilal Khan", "Lahore", "923214445566", "Enterprise", 12000, 300, 200, 1, "elite"),
        ("PowerHouse Gym", "Usman Ali", "Hyderabad", "923335557788", "Basic", 2500, 60, 4, 0, "powerhouse"),
    ]
    gym_ids = []
    for name, owner, city, phone, plan, fee, maxm, exp_days, paid, uname in gyms:
        expiry = (t + timedelta(days=exp_days)).isoformat()
        cur.execute(
            """INSERT INTO gyms (name, owner_name, city, phone, plan, software_fee,
               max_members, status, expiry_date, software_paid)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (name, owner, city, phone, plan, fee, maxm, "Active", expiry, paid),
        )
        gid = cur.lastrowid
        gym_ids.append(gid)
        cur.execute(
            "INSERT INTO gym_users (gym_id, username, password_hash) VALUES (?,?,?)",
            (gid, uname, hash_password("gym123")),
        )
        for pname, days, pfee in (("Monthly", 30, 3000), ("Quarterly", 90, 7500), ("Annual", 365, 30000)):
            cur.execute(
                "INSERT INTO membership_plans (gym_id, name, duration_days, fee) VALUES (?,?,?,?)",
                (gid, pname, days, pfee),
            )

    sample_members = {
        gym_ids[0]: [
            ("Hamza Sheikh", "923011234567", "Monthly", 3000, -5),
            ("Ayesha Noor", "923027654321", "Quarterly", 7500, 20),
            ("Saad Malik", "923041112222", "Monthly", 3000, 2),
            ("Zainab Fatima", "923050001111", "Annual", 30000, 200),
            ("Omar Farooq", "923061239876", "Monthly", 3000, -12),
            ("Sana Javed", "923073334444", "Monthly", 3000, 15),
            ("Kamran Yousaf", "923089998888", "Quarterly", 7500, 40),
            ("Maryam Iqbal", "923095556666", "Monthly", 3000, 7),
        ],
        gym_ids[1]: [
            ("Faisal Hussain", "923111234000", "Annual", 36000, 150),
            ("Rabia Anwar", "923122345111", "Monthly", 4000, 10),
            ("Danish Ahmed", "923133456222", "Monthly", 4000, -3),
            ("Hira Baig", "923144567333", "Quarterly", 10500, 60),
            ("Tariq Mehmood", "923155678444", "Monthly", 4000, -20),
            ("Nida Rafiq", "923166789555", "Monthly", 4000, 25),
            ("Adeel Qureshi", "923177890666", "Quarterly", 10500, 5),
        ],
        gym_ids[2]: [
            ("Waqar Hassan", "923211112222", "Monthly", 2500, -8),
            ("Mehwish Tariq", "923222223333", "Monthly", 2500, 12),
            ("Imran Shah", "923233334444", "Monthly", 2500, 3),
            ("Hina Rehman", "923244445555", "Quarterly", 6500, 45),
            ("Asad Mirza", "923255556666", "Monthly", 2500, -1),
            ("Kiran Zafar", "923266667777", "Monthly", 2500, 18),
        ],
    }
    receipt_seq = 1000
    for gid, members in sample_members.items():
        for name, phone, plan, fee, due_offset in members:
            join = (t - timedelta(days=60)).isoformat()
            due = (t + timedelta(days=due_offset)).isoformat()
            cur.execute(
                """INSERT INTO members (gym_id, name, phone, plan, fee, join_date, due_date)
                   VALUES (?,?,?,?,?,?,?)""",
                (gid, name, phone, plan, fee, join, due),
            )
            mid = cur.lastrowid
            receipt_seq += 1
            cur.execute(
                """INSERT INTO payments (gym_id, member_id, amount, paid_on, receipt_no)
                   VALUES (?,?,?,?,?)""",
                (gid, mid, fee, (t - timedelta(days=30)).isoformat(), f"RCT-{gid}-{receipt_seq}"),
            )
        for d in range(0, 6):
            # Check in some members on recent days for attendance history
            day = (t - timedelta(days=d)).isoformat()
            for idx, row in enumerate(cur.execute("SELECT id FROM members WHERE gym_id=? ORDER BY id",
                                                  (gid,)).fetchall()):
                if (idx + d) % 2 == 0:
                    cur.execute(
                        "INSERT OR IGNORE INTO attendance (gym_id, member_id, day, checked_at) VALUES (?,?,?,?)",
                        (gid, row["id"], day, f"{day}T0{7 + (idx % 3)}:00:00"),
                    )

    cur.execute(
        "INSERT INTO subscriptions (gym_id, amount, paid_on) VALUES (?,?,?)",
        (gym_ids[0], 5000, (t - timedelta(days=5)).isoformat()),
    )
    cur.execute(
        "INSERT INTO subscriptions (gym_id, amount, paid_on) VALUES (?,?,?)",
        (gym_ids[1], 12000, (t - timedelta(days=5)).isoformat()),
    )
    cur.execute(
        "INSERT INTO announcements (title, message, kind, enabled) VALUES (?,?,?,1)",
        ("Welcome to AureFit", "Fee reminders are now available via WhatsApp. Happy training!", "General"),
    )
    conn.commit()
    conn.close()


# ---------- Super admin ----------

def get_super_admin_by_username(username: str):
    conn = get_conn()
    row = conn.execute("SELECT * FROM super_admins WHERE username=?", (username,)).fetchone()
    conn.close()
    return _row(row)


# ---------- Gym owners (tenant users) ----------

def get_gym_user_by_username(username: str):
    conn = get_conn()
    row = conn.execute("SELECT * FROM gym_users WHERE username=?", (username,)).fetchone()
    conn.close()
    return _row(row)


def get_gym_owner_user(gym_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM gym_users WHERE gym_id=? ORDER BY id LIMIT 1", (gym_id,)).fetchone()
    conn.close()
    return _row(row)


def set_gym_password(gym_id: int, password_hash: str):
    conn = get_conn()
    conn.execute("UPDATE gym_users SET password_hash=? WHERE gym_id=?", (password_hash, gym_id))
    conn.commit()
    conn.close()


def set_user_password(gym_id: int, plain_password: str):
    """Hash and store a new password for the gym owner. Used by super_admin reset."""
    from auth import hash_password  # local import avoids a circular import

    set_gym_password(gym_id, hash_password(plain_password))


# ---------- Gyms ----------

def list_gyms(search: str = "", status: str = "All"):
    conn = get_conn()
    rows = _rows(conn.execute("SELECT * FROM gyms ORDER BY id").fetchall())
    conn.close()
    out = []
    for g in rows:
        state = gym_subscription_state(g)
        if search and search.lower() not in (g["name"] + g["city"] + g["owner_name"]).lower():
            continue
        if status != "All" and state != status:
            continue
        g["state"] = state
        out.append(g)
    return out


def get_gym(gym_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM gyms WHERE id=?", (gym_id,)).fetchone()
    conn.close()
    return _row(row)


def create_gym(data: dict, username: str, password_hash: str):
    conn = get_conn()
    try:
        conn.execute("BEGIN")
        cur = conn.execute(
            """INSERT INTO gyms (name, owner_name, city, phone, plan, software_fee,
               max_members, status, expiry_date, software_paid)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (data["name"], data["owner_name"], data["city"], data["phone"], data["plan"],
             data["software_fee"], data["max_members"], "Active", data["expiry_date"], 1),
        )
        gid = cur.lastrowid
        conn.execute(
            "INSERT INTO gym_users (gym_id, username, password_hash) VALUES (?,?,?)",
            (gid, username, password_hash),
        )
        conn.commit()
        return gid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_gym(gym_id: int, data: dict):
    conn = get_conn()
    conn.execute(
        """UPDATE gyms SET name=?, owner_name=?, city=?, phone=?, plan=?,
           software_fee=?, max_members=?, expiry_date=? WHERE id=?""",
        (data["name"], data["owner_name"], data["city"], data["phone"], data["plan"],
         data["software_fee"], data["max_members"], data["expiry_date"], gym_id),
    )
    conn.commit()
    conn.close()


def set_gym_status(gym_id: int, status: str):
    conn = get_conn()
    conn.execute("UPDATE gyms SET status=? WHERE id=?", (status, gym_id))
    conn.commit()
    conn.close()


def extend_gym(gym_id: int, days: int = 30) -> str:
    gym = get_gym(gym_id)
    base = max(date.fromisoformat(gym["expiry_date"]), today())
    new_expiry = (base + timedelta(days=days)).isoformat()
    conn = get_conn()
    conn.execute("UPDATE gyms SET expiry_date=?, status='Active' WHERE id=?", (new_expiry, gym_id))
    conn.commit()
    conn.close()
    return new_expiry


def set_gym_member_limit(gym_id: int, limit: int):
    conn = get_conn()
    conn.execute("UPDATE gyms SET max_members=? WHERE id=?", (limit, gym_id))
    conn.commit()
    conn.close()


def set_software_paid(gym_id: int, paid: bool):
    conn = get_conn()
    conn.execute("UPDATE gyms SET software_paid=? WHERE id=?", (1 if paid else 0, gym_id))
    conn.commit()
    conn.close()


def delete_gym(gym_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM gyms WHERE id=?", (gym_id,))  # cascades to all tenant tables
    conn.commit()
    conn.close()


def gym_subscription_state(gym: dict) -> str:
    """Return Active, Expiring Soon, Expired or Suspended."""
    if gym["status"] in ("Suspended", "Expired"):
        return gym["status"]
    exp = date.fromisoformat(gym["expiry_date"])
    if exp < today():
        return "Expired"
    if (exp - today()).days <= 7:
        return "Expiring Soon"
    return "Active"


# ---------- Membership plans ----------

def list_plans(gym_id: int):
    conn = get_conn()
    rows = _rows(conn.execute(
        "SELECT * FROM membership_plans WHERE gym_id=? ORDER BY duration_days", (gym_id,)
    ).fetchall())
    conn.close()
    return rows


# ---------- Members (tenant scoped) ----------

def list_members(gym_id: int, search: str = "", plan: str = "All", status: str = "All"):
    conn = get_conn()
    sql = "SELECT * FROM members WHERE gym_id=?"
    params = [gym_id]
    if search:
        sql += " AND (name LIKE ? OR phone LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if plan != "All":
        sql += " AND plan=?"
        params.append(plan)
    sql += " ORDER BY name"
    rows = _rows(conn.execute(sql, params).fetchall())
    conn.close()
    out = []
    for m in rows:
        m["status"] = member_status(m)
        if status == "Active" and m["status"] == "Overdue":
            continue
        if status == "Expired" and m["status"] != "Overdue":
            continue
        out.append(m)
    return out


def count_members(gym_id: int) -> int:
    conn = get_conn()
    n = conn.execute("SELECT COUNT(*) FROM members WHERE gym_id=?", (gym_id,)).fetchone()[0]
    conn.close()
    return n


def get_member(member_id: int, gym_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM members WHERE id=? AND gym_id=?", (member_id, gym_id)).fetchone()
    conn.close()
    m = _row(row)
    if m:
        m["status"] = member_status(m)
    return m


def add_member(gym_id: int, data: dict) -> int:
    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO members (gym_id, name, phone, plan, fee, join_date, due_date)
           VALUES (?,?,?,?,?,?,?)""",
        (gym_id, data["name"], data["phone"], data["plan"], data["fee"],
         data["join_date"], data["due_date"]),
    )
    mid = cur.lastrowid
    conn.commit()
    conn.close()
    return mid


def update_member(member_id: int, gym_id: int, data: dict):
    conn = get_conn()
    conn.execute(
        """UPDATE members SET name=?, phone=?, plan=?, fee=?, join_date=?, due_date=?
           WHERE id=? AND gym_id=?""",
        (data["name"], data["phone"], data["plan"], data["fee"],
         data["join_date"], data["due_date"], member_id, gym_id),
    )
    conn.commit()
    conn.close()


def delete_member(member_id: int, gym_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM members WHERE id=? AND gym_id=?", (member_id, gym_id))
    conn.commit()
    conn.close()


def member_status(member: dict) -> str:
    due = date.fromisoformat(member["due_date"])
    if due < today():
        return "Overdue"
    if (due - today()).days <= 5:
        return "Due Soon"
    return "Paid"


# ---------- Payments (tenant scoped) ----------

def next_receipt_no(gym_id: int) -> str:
    conn = get_conn()
    n = conn.execute("SELECT COUNT(*) FROM payments").fetchone()[0] + 1
    conn.close()
    return f"RCT-{gym_id}-{datetime.now().strftime('%Y%m%d')}-{n:05d}"


def record_payment(gym_id: int, member_id: int, amount: float, receipt_no: str = None):
    """Insert a payment and advance due date by plan length, in one transaction.

    Returns the new due date. If receipt_no is omitted a unique one is generated.
    """
    if not receipt_no:
        receipt_no = next_receipt_no(gym_id)
    conn = get_conn()
    try:
        conn.execute("BEGIN")
        member = conn.execute(
            "SELECT * FROM members WHERE id=? AND gym_id=?", (member_id, gym_id)
        ).fetchone()
        if not member:
            raise ValueError("Member not found for this gym")
        days = PLAN_DAYS.get(member["plan"], 30)
        base = max(date.fromisoformat(member["due_date"]), today())
        new_due = (base + timedelta(days=days)).isoformat()
        conn.execute(
            "INSERT INTO payments (gym_id, member_id, amount, paid_on, receipt_no) VALUES (?,?,?,?,?)",
            (gym_id, member_id, amount, today().isoformat(), receipt_no),
        )
        conn.execute("UPDATE members SET due_date=? WHERE id=? AND gym_id=?",
                     (new_due, member_id, gym_id))
        conn.commit()
        return new_due
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_payment_by_receipt(gym_id: int, receipt_no: str):
    conn = get_conn()
    row = conn.execute(
        """SELECT p.*, m.name AS member_name, m.phone AS member_phone, m.plan AS member_plan,
           m.due_date AS member_due FROM payments p JOIN members m ON m.id=p.member_id
           WHERE p.gym_id=? AND p.receipt_no=?""",
        (gym_id, receipt_no),
    ).fetchone()
    conn.close()
    return _row(row)


def list_payments(gym_id: int, search_day: str = ""):
    conn = get_conn()
    sql = """SELECT p.*, m.name AS member_name FROM payments p
             JOIN members m ON m.id = p.member_id WHERE p.gym_id=?"""
    params = [gym_id]
    if search_day:
        sql += " AND p.paid_on=?"
        params.append(search_day)
    sql += " ORDER BY p.id DESC LIMIT 200"
    rows = _rows(conn.execute(sql, params).fetchall())
    conn.close()
    return rows


def monthly_collected(gym_id: int) -> float:
    prefix = today().strftime("%Y-%m")
    conn = get_conn()
    total = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM payments WHERE gym_id=? AND paid_on LIKE ?",
        (gym_id, prefix + "%"),
    ).fetchone()[0]
    conn.close()
    return float(total)


def monthly_collection_series(gym_id: int, months: int = 6):
    """Return (labels, totals) for the last N months of collected fees."""
    labels, totals = [], []
    t = today().replace(day=1)
    conn = get_conn()
    for i in range(months - 1, -1, -1):
        y, m = t.year, t.month - i
        while m <= 0:
            m += 12
            y -= 1
        key = f"{y:04d}-{m:02d}"
        total = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM payments WHERE gym_id=? AND paid_on LIKE ?",
            (gym_id, key + "%"),
        ).fetchone()[0]
        labels.append(key)
        totals.append(float(total))
    conn.close()
    return labels, totals


# ---------- Attendance (tenant scoped) ----------

def check_in(gym_id: int, member_id: int) -> bool:
    """Return True if checked in, False if already checked in today."""
    now = datetime.now()
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO attendance (gym_id, member_id, day, checked_at) VALUES (?,?,?,?)",
            (gym_id, member_id, now.date().isoformat(), now.isoformat(timespec="seconds")),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def attendance_for_day(gym_id: int, day: str):
    conn = get_conn()
    rows = _rows(conn.execute(
        """SELECT a.checked_at, a.day, m.name, m.phone FROM attendance a
           JOIN members m ON m.id=a.member_id
           WHERE a.gym_id=? AND a.day=? ORDER BY a.checked_at DESC""",
        (gym_id, day),
    ).fetchall())
    conn.close()
    return rows


def todays_checkins(gym_id: int):
    """Today's check-in log for one gym. Used by the dashboard KPIs and check-in log."""
    return attendance_for_day(gym_id, today().isoformat())


# ---------- SaaS subscriptions (platform billing) ----------

def list_subscription_payments(gym_id: int):
    conn = get_conn()
    rows = _rows(conn.execute(
        "SELECT * FROM subscriptions WHERE gym_id=? ORDER BY id DESC", (gym_id,)
    ).fetchall())
    conn.close()
    return rows


def record_subscription_payment(gym_id: int, amount: float):
    conn = get_conn()
    conn.execute(
        "INSERT INTO subscriptions (gym_id, amount, paid_on) VALUES (?,?,?)",
        (gym_id, amount, today().isoformat()),
    )
    conn.execute("UPDATE gyms SET software_paid=1 WHERE id=?", (gym_id,))
    conn.commit()
    conn.close()


# ---------- Announcements ----------

def list_announcements():
    conn = get_conn()
    rows = _rows(conn.execute("SELECT * FROM announcements ORDER BY id DESC").fetchall())
    conn.close()
    return rows


def get_active_announcements():
    conn = get_conn()
    rows = _rows(conn.execute(
        "SELECT * FROM announcements WHERE enabled=1 ORDER BY id DESC"
    ).fetchall())
    conn.close()
    return rows


def get_active_announcement():
    """Newest enabled announcement, or None. Used by the gym dashboard banner."""
    rows = get_active_announcements()
    return rows[0] if rows else None


def save_announcement(*args):
    """Publish or update an announcement.

    Accepts either:
      save_announcement(message)                       -> new live banner, others disabled
      save_announcement(ann_id, title, message, kind)  -> update or insert (legacy form)
    """
    conn = get_conn()
    if len(args) == 1:
        message = args[0].strip()
        conn.execute("UPDATE announcements SET enabled=0")
        conn.execute(
            "INSERT INTO announcements (title, message, kind, enabled) VALUES (?,?,?,1)",
            ("Announcement", message, "General"),
        )
    else:
        ann_id, title, message, kind = args
        if ann_id:
            conn.execute(
                "UPDATE announcements SET title=?, message=?, kind=? WHERE id=?",
                (title, message, kind, ann_id),
            )
        else:
            conn.execute(
                "INSERT INTO announcements (title, message, kind, enabled) VALUES (?,?,?,1)",
                (title, message, kind),
            )
    conn.commit()
    conn.close()


def set_announcement_enabled(ann_id: int, enabled: bool):
    conn = get_conn()
    conn.execute("UPDATE announcements SET enabled=? WHERE id=?", (1 if enabled else 0, ann_id))
    conn.commit()
    conn.close()


def delete_announcement(ann_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM announcements WHERE id=?", (ann_id,))
    conn.commit()
    conn.close()


# ---------- Platform stats ----------

def platform_stats():
    gyms = list_gyms()
    conn = get_conn()
    members = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
    conn.close()
    active = [g for g in gyms if g["state"] in ("Active", "Expiring Soon")]
    inactive = [g for g in gyms if g["state"] in ("Suspended", "Expired")]
    revenue = sum(g["software_fee"] for g in active if g["software_paid"])
    return {
        "total_gyms": len(gyms),
        "active_gyms": len(active),
        "inactive_gyms": len(inactive),
        "revenue": revenue,
        "members": members,
    }


def gym_growth_series(months: int = 6):
    """Cumulative count of gyms by registration month (uses created_at)."""
    gyms = list_gyms()
    labels, counts = [], []
    t = today().replace(day=1)
    for i in range(months - 1, -1, -1):
        y, m = t.year, t.month - i
        while m <= 0:
            m += 12
            y -= 1
        key = f"{y:04d}-{m:02d}"
        labels.append(key)
        counts.append(sum(1 for g in gyms if (g.get("created_at") or "")[:7] <= key))
    return labels, counts