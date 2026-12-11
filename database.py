"""SQLite persistence layer for the Gym SaaS.

Creates the schema on first run and seeds sample data
(1 super admin + 3 gyms with members).
"""
import sqlite3
import hashlib
import os
from datetime import date, datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gymsaas.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def today() -> date:
    return date.today()


def init_db():
    """Create tables and seed sample data if the DB is empty."""
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('super_admin','gym_owner')),
            gym_id INTEGER,
            FOREIGN KEY (gym_id) REFERENCES gyms(id) ON DELETE CASCADE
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
            FOREIGN KEY (gym_id) REFERENCES gyms(id) ON DELETE CASCADE,
            FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_payments_gym ON payments(gym_id);
        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gym_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            checked_at TEXT NOT NULL,
            FOREIGN KEY (gym_id) REFERENCES gyms(id) ON DELETE CASCADE,
            FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_checkins_gym ON checkins(gym_id);
        CREATE TABLE IF NOT EXISTS announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()

    count = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count == 0:
        _seed(conn)
    conn.close()


def _seed(conn):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (username, password_hash, role, gym_id) VALUES (?,?,?,NULL)",
        ("admin", hash_password("admin123"), "super_admin"),
    )
    t = today()
    gyms = [
        # name, owner, city, phone, plan, fee, max, status, expiry_days, paid
        ("Iron Temple Fitness", "Ahmed Raza", "Lahore", "923001112233", "Pro", 5000, 100, "Active", 120, 1),
        ("Titan Gym & Spa", "Bilal Khan", "Karachi", "923214445566", "Enterprise", 12000, 300, "Active", 200, 1),
        ("Power House Gym", "Usman Ali", "Islamabad", "923335557788", "Basic", 2500, 60, "Active", 4, 0),
    ]
    gym_ids = []
    for g in gyms:
        expiry = (t + timedelta(days=g[8])).isoformat()
        cur.execute(
            """INSERT INTO gyms (name, owner_name, city, phone, plan, software_fee,
               max_members, status, expiry_date, software_paid)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (g[0], g[1], g[2], g[3], g[4], g[5], g[6], g[7], expiry, g[9]),
        )
        gym_ids.append(cur.lastrowid)

    owner_usernames = ["iron", "titan", "powerhouse"]
    for uname, gid in zip(owner_usernames, gym_ids):
        cur.execute(
            "INSERT INTO users (username, password_hash, role, gym_id) VALUES (?,?,?,?)",
            (uname, hash_password("gym123"), "gym_owner", gid),
        )

    members_seed = {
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
    for gid, mems in members_seed.items():
        for name, phone, plan, fee, due_offset in mems:
            join = (t - timedelta(days=60)).isoformat()
            due = (t + timedelta(days=due_offset)).isoformat()
            cur.execute(
                """INSERT INTO members (gym_id, name, phone, plan, fee, join_date, due_date)
                   VALUES (?,?,?,?,?,?,?)""",
                (gid, name, phone, plan, fee, join, due),
            )
    cur.execute(
        "INSERT INTO announcements (message, enabled) VALUES (?,1)",
        ("Welcome to the new Gym SaaS platform! Fee reminders now sent via WhatsApp.",),
    )
    conn.commit()


# ---------- Users & auth ----------

def authenticate(username: str, password: str):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM users WHERE username=? AND password_hash=?",
        (username.strip(), hash_password(password)),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def set_user_password(gym_id: int, new_password: str):
    conn = get_conn()
    conn.execute(
        "UPDATE users SET password_hash=? WHERE gym_id=? AND role='gym_owner'",
        (hash_password(new_password), gym_id),
    )
    conn.commit()
    conn.close()


def get_user_by_id(user_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_gym_owner_user(gym_id: int):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM users WHERE gym_id=? AND role='gym_owner'", (gym_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# ---------- Gyms ----------

def list_gyms():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM gyms ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_gym(gym_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM gyms WHERE id=?", (gym_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def create_gym(data: dict, username: str, password: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO gyms (name, owner_name, city, phone, plan, software_fee,
           max_members, status, expiry_date, software_paid)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (
            data["name"], data["owner_name"], data["city"], data["phone"],
            data["plan"], data["software_fee"], data["max_members"],
            "Active", data["expiry_date"], 1,
        ),
    )
    gid = cur.lastrowid
    cur.execute(
        "INSERT INTO users (username, password_hash, role, gym_id) VALUES (?,?,?,?)",
        (username, hash_password(password), "gym_owner", gid),
    )
    conn.commit()
    conn.close()
    return gid


def update_gym(gym_id: int, data: dict):
    conn = get_conn()
    conn.execute(
        """UPDATE gyms SET name=?, owner_name=?, city=?, phone=?, plan=?,
           software_fee=?, max_members=?, expiry_date=? WHERE id=?""",
        (
            data["name"], data["owner_name"], data["city"], data["phone"],
            data["plan"], data["software_fee"], data["max_members"],
            data["expiry_date"], gym_id,
        ),
    )
    conn.commit()
    conn.close()


def set_gym_status(gym_id: int, status: str):
    conn = get_conn()
    conn.execute("UPDATE gyms SET status=? WHERE id=?", (status, gym_id))
    conn.commit()
    conn.close()


def extend_gym(gym_id: int, days: int = 30):
    gym = get_gym(gym_id)
    base = max(date.fromisoformat(gym["expiry_date"]), today())
    new_expiry = (base + timedelta(days=days)).isoformat()
    conn = get_conn()
    conn.execute(
        "UPDATE gyms SET expiry_date=?, status='Active' WHERE id=?",
        (new_expiry, gym_id),
    )
    conn.commit()
    conn.close()
    return new_expiry


def set_software_paid(gym_id: int, paid: bool):
    conn = get_conn()
    conn.execute(
        "UPDATE gyms SET software_paid=? WHERE id=?", (1 if paid else 0, gym_id)
    )
    conn.commit()
    conn.close()


def delete_gym(gym_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM users WHERE gym_id=?", (gym_id,))
    conn.execute("DELETE FROM gyms WHERE id=?", (gym_id,))
    conn.commit()
    conn.close()


def gym_subscription_state(gym: dict) -> str:
    """Return 'Active', 'Expiring Soon', or 'Expired' based on status and date."""
    if gym["status"] in ("Suspended", "Expired"):
        return gym["status"]
    exp = date.fromisoformat(gym["expiry_date"])
    if exp < today():
        return "Expired"
    if (exp - today()).days <= 7:
        return "Expiring Soon"
    return "Active"


# ---------- Members ----------

def list_members(gym_id: int, search: str = ""):
    conn = get_conn()
    if search:
        rows = conn.execute(
            """SELECT * FROM members WHERE gym_id=? AND (name LIKE ? OR phone LIKE ?)
               ORDER BY name""",
            (gym_id, f"%{search}%", f"%{search}%"),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM members WHERE gym_id=? ORDER BY name", (gym_id,)
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def count_members(gym_id: int) -> int:
    conn = get_conn()
    n = conn.execute("SELECT COUNT(*) FROM members WHERE gym_id=?", (gym_id,)).fetchone()[0]
    conn.close()
    return n


def get_member(member_id: int, gym_id: int):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM members WHERE id=? AND gym_id=?", (member_id, gym_id)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def add_member(gym_id: int, data: dict):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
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


# ---------- Payments ----------

def record_payment(gym_id: int, member_id: int, amount: float):
    """Log a payment and extend member due date by 30 days."""
    member = get_member(member_id, gym_id)
    base = max(date.fromisoformat(member["due_date"]), today())
    new_due = (base + timedelta(days=30)).isoformat()
    conn = get_conn()
    conn.execute(
        "INSERT INTO payments (gym_id, member_id, amount, paid_on) VALUES (?,?,?,?)",
        (gym_id, member_id, amount, today().isoformat()),
    )
    conn.execute(
        "UPDATE members SET due_date=? WHERE id=? AND gym_id=?",
        (new_due, member_id, gym_id),
    )
    conn.commit()
    conn.close()
    return new_due


def list_payments(gym_id: int, limit: int = 50):
    conn = get_conn()
    rows = conn.execute(
        """SELECT p.*, m.name AS member_name FROM payments p
           JOIN members m ON m.id = p.member_id
           WHERE p.gym_id=? ORDER BY p.id DESC LIMIT ?""",
        (gym_id, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def monthly_collected(gym_id: int) -> float:
    prefix = today().strftime("%Y-%m")
    conn = get_conn()
    total = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM payments WHERE gym_id=? AND paid_on LIKE ?",
        (gym_id, prefix + "%"),
    ).fetchone()[0]
    conn.close()
    return float(total)


# ---------- Check-ins ----------

def check_in(gym_id: int, member_id: int):
    conn = get_conn()
    conn.execute(
        "INSERT INTO checkins (gym_id, member_id, checked_at) VALUES (?,?,?)",
        (gym_id, member_id, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()


def todays_checkins(gym_id: int):
    conn = get_conn()
    rows = conn.execute(
        """SELECT c.checked_at, m.name FROM checkins c
           JOIN members m ON m.id = c.member_id
           WHERE c.gym_id=? AND c.checked_at LIKE ? ORDER BY c.id DESC""",
        (gym_id, today().isoformat() + "%"),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------- Announcements ----------

def get_active_announcement():
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM announcements WHERE enabled=1 ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def list_announcements():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM announcements ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_announcement(message: str):
    conn = get_conn()
    conn.execute("UPDATE announcements SET enabled=0")
    conn.execute("INSERT INTO announcements (message, enabled) VALUES (?,1)", (message,))
    conn.commit()
    conn.close()


def set_announcement_enabled(ann_id: int, enabled: bool):
    conn = get_conn()
    conn.execute("UPDATE announcements SET enabled=? WHERE id=?", (1 if enabled else 0, ann_id))
    conn.commit()
    conn.close()


# ---------- Platform stats ----------

def platform_stats():
    gyms = list_gyms()
    conn = get_conn()
    members = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
    conn.close()
    active = [g for g in gyms if gym_subscription_state(g) in ("Active", "Expiring Soon")]
    suspended = [g for g in gyms if gym_subscription_state(g) in ("Suspended", "Expired")]
    revenue = sum(g["software_fee"] for g in active if g["software_paid"])
    return {
        "total_gyms": len(gyms),
        "active_gyms": len(active),
        "inactive_gyms": len(suspended),
        "revenue": revenue,
        "members": members,
    }