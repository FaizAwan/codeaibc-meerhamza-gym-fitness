"""Entry point for the Gym & Fitness Club Management SaaS (NiceGUI).

Run with: python main.py
"""
from nicegui import app, ui

import database as db
from super_admin import build_super_admin_page
from gym_portal import build_gym_dashboard_page

# Serve the shared stylesheet with extra animations
app.add_static_files("/static", "static")

# Store the session user in app.storage.user (persisted per browser)
DEMO_CREDENTIALS = {
    "super": ("admin", "admin123"),
    "gym": ("iron", "gym123"),
}

CUSTOM_CSS = """
body { font-family: Inter, system-ui, sans-serif; }
.fade-slide { animation: fadeSlide .45s ease both; }
@keyframes fadeSlide {
  from { opacity: 0; transform: translateY(14px); }
  to   { opacity: 1; transform: translateY(0); }
}
.hover-lift { transition: transform .2s ease, box-shadow .2s ease; }
.hover-lift:hover { transform: translateY(-3px) scale(1.01); box-shadow: 0 12px 30px rgba(0,0,0,.25); }
.kpi-value { font-variant-numeric: tabular-nums; }
.emerald { color: #10b981; }
.violet  { color: #8b5cf6; }
.blue    { color: #3b82f6; }
"""


def apply_theme():
    """Apply dark/light theme based on user preference (default dark)."""
    dark = app.storage.user.get("dark", True)
    ui.dark_mode().bind_value(app.storage.user, "dark")
    ui.add_head_html(f"<style>{CUSTOM_CSS}</style>")
    return dark


def require_role(role: str):
    """Redirect to login if not authenticated with the right role."""
    user = app.storage.user.get("user")
    if not user:
        ui.navigate.to("/login")
        return None
    if user["role"] != role:
        ui.navigate.to("/login")
        return None
    return user


@ui.page("/")
def root():
    ui.navigate.to("/login")


@ui.page("/login")
def login_page():
    apply_theme()
    ui.colors(primary="#10b981")

    def do_login(username: str, password: str):
        user = db.authenticate(username, password)
        if not user:
            ui.notify("Invalid username or password", type="negative")
            return
        _login_user(user)

    def _login_user(user: dict):
        if user["role"] == "gym_owner":
            gym = db.get_gym(user["gym_id"])
            state = db.gym_subscription_state(gym)
            if state in ("Suspended", "Expired"):
                app.storage.user["user"] = None
                ui.navigate.to("/locked")
                return
        app.storage.user["user"] = {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
            "gym_id": user["gym_id"],
        }
        ui.notify("Welcome back! Redirecting...", type="positive")
        ui.navigate.to("/super-admin" if user["role"] == "super_admin" else "/gym-dashboard")

    with ui.column().classes("absolute-center items-center fade-slide w-full max-w-md px-4"):
        with ui.card().classes("w-full p-8 hover-lift"):
            ui.label("GymSaaS").classes("text-3xl font-bold emerald")
            ui.label("Sign in to manage your fitness business").classes("text-sm opacity-70 mb-4")
            username = ui.input("Username").props("outlined dense").classes("w-full")
            password = ui.input("Password", password=True, password_toggle_button=True) \
                .props("outlined dense").classes("w-full")
            password.on("keydown.enter", lambda: do_login(username.value, password.value))
            ui.button("Sign In", on_click=lambda: do_login(username.value, password.value)) \
                .props("unelevated color=primary").classes("w-full mt-2")
            ui.separator().classes("my-4")
            ui.label("Quick demo access").classes("text-xs opacity-60")
            with ui.row().classes("w-full gap-2"):
                ui.button("Demo Super Admin", on_click=lambda: do_login(*DEMO_CREDENTIALS["super"])) \
                    .props("outline color=violet").classes("flex-1")
                ui.button("Demo Gym Owner", on_click=lambda: do_login(*DEMO_CREDENTIALS["gym"])) \
                    .props("outline color=blue").classes("flex-1")
            ui.button(icon="dark_mode", on_click=lambda: app.storage.user.update(
                dark=not app.storage.user.get("dark", True))).props("flat round").classes("absolute top-2 right-2")


@ui.page("/locked")
def locked_page():
    apply_theme()
    with ui.column().classes("absolute-center items-center fade-slide text-center px-6"):
        ui.icon("lock", size="80px").classes("violet")
        ui.label("Subscription Expired").classes("text-3xl font-bold mt-4")
        ui.label("Please Contact Support to reactivate your gym account.") \
            .classes("opacity-70 mt-2")
        ui.button("Back to Login", on_click=lambda: ui.navigate.to("/login")) \
            .props("unelevated color=primary").classes("mt-6")


@ui.page("/super-admin")
def super_admin_route():
    apply_theme()
    user = require_role("super_admin")
    if user:
        build_super_admin_page()


@ui.page("/gym-dashboard")
def gym_dashboard_route():
    apply_theme()
    user = require_role("gym_owner")
    if user:
        gym = db.get_gym(user["gym_id"])
        if db.gym_subscription_state(gym) in ("Suspended", "Expired"):
            app.storage.user["user"] = None
            ui.navigate.to("/locked")
            return
        build_gym_dashboard_page(user)


@ui.page("/logout")
def logout():
    app.storage.user["user"] = None
    ui.navigate.to("/login")


db.init_db()

ui.run(
    title="GymSaaS",
    storage_secret="change-me-in-production",
    port=8080,
    reload=False,
)