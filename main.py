"""Entry point for AureFit – Premium Gym Management (NiceGUI).

Run with: python main.py
"""
from nicegui import app, ui

import database as db
from super_admin import build_super_admin_page
from gym_portal import build_gym_dashboard_page

# Serve the shared stylesheet (glassmorphism login, animations, portals)
app.add_static_files("/static", "static")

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

LOGIN_CSS = """
/* ---------- AureFit login ---------- */
.aurefit-login-bg {
  position: fixed; inset: 0; overflow: hidden; z-index: 0;
  background: radial-gradient(ellipse at 20% 10%, #0b1f1a 0%, #050608 45%, #000 100%);
}
.aurefit-orb {
  position: absolute; border-radius: 50%; filter: blur(70px); opacity: .55;
  animation: orbFloat 18s ease-in-out infinite alternate;
}
.aurefit-orb.o1 { width: 420px; height: 420px; left: -80px; top: -60px;
  background: radial-gradient(circle, #10b981 0%, transparent 70%); }
.aurefit-orb.o2 { width: 380px; height: 380px; right: -60px; bottom: -80px;
  background: radial-gradient(circle, #3b82f6 0%, transparent 70%); animation-duration: 22s; }
.aurefit-orb.o3 { width: 300px; height: 300px; right: 25%; top: 30%;
  background: radial-gradient(circle, #a78bfa 0%, transparent 70%); opacity: .35; animation-duration: 26s; }
@keyframes orbFloat {
  0%   { transform: translate(0,0) scale(1); }
  100% { transform: translate(60px,-40px) scale(1.12); }
}
.aurefit-particle {
  position: absolute; width: 4px; height: 4px; border-radius: 50%;
  background: #6ee7b7; box-shadow: 0 0 10px #10b981, 0 0 20px #10b981;
  animation: particleRise linear infinite; opacity: 0;
}
@keyframes particleRise {
  0%   { transform: translateY(0) translateX(0); opacity: 0; }
  15%  { opacity: .9; }
  100% { transform: translateY(-110vh) translateX(40px); opacity: 0; }
}
.aurefit-shape {
  position: absolute; border: 1px solid rgba(110,231,183,.18);
  animation: shapeSpin linear infinite; border-radius: 14px;
}
.aurefit-shape.s1 { width: 90px; height: 90px; left: 8%; top: 18%; animation-duration: 30s; }
.aurefit-shape.s2 { width: 60px; height: 60px; right: 10%; top: 12%; animation-duration: 24s; border-color: rgba(147,197,253,.22); border-radius: 50%; }
.aurefit-shape.s3 { width: 120px; height: 120px; left: 12%; bottom: 10%; animation-duration: 36s; border-color: rgba(196,181,253,.16); }
.aurefit-shape.s4 { width: 70px; height: 70px; right: 18%; bottom: 16%; animation-duration: 28s; }
@keyframes shapeSpin {
  0%   { transform: rotate(0deg) translateY(0); }
  50%  { transform: rotate(180deg) translateY(-18px); }
  100% { transform: rotate(360deg) translateY(0); }
}
.aurefit-float { position: absolute; color: rgba(110,231,183,.35); animation: floatIcon 9s ease-in-out infinite; }
.aurefit-float.f1 { left: 4%; top: 52%; }
.aurefit-float.f2 { right: 6%; top: 40%; animation-delay: -3s; color: rgba(147,197,253,.3); }
.aurefit-float.f3 { left: 45%; bottom: 8%; animation-delay: -6s; color: rgba(196,181,253,.28); }
@keyframes floatIcon {
  0%, 100% { transform: translateY(0) rotate(0deg); }
  50%      { transform: translateY(-22px) rotate(8deg); }
}
.aurefit-beam {
  position: absolute; left: -30%; top: 0; width: 60%; height: 100%;
  background: linear-gradient(100deg, transparent 0%, rgba(110,231,183,.08) 50%, transparent 100%);
  animation: beamMove 12s ease-in-out infinite;
}
@keyframes beamMove {
  0%   { transform: translateX(0); }
  100% { transform: translateX(260%); }
}

.aurefit-card {
  position: relative; z-index: 2; width: 100%; max-width: 440px;
  padding: 2.4rem 2.2rem; border-radius: 26px;
  background: rgba(15,23,27,.55);
  backdrop-filter: blur(22px) saturate(140%); -webkit-backdrop-filter: blur(22px) saturate(140%);
  border: 1px solid rgba(255,255,255,.10);
  box-shadow: 0 30px 80px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.06);
  animation: cardIn 1s cubic-bezier(.2,.8,.2,1) both;
}
@keyframes cardIn {
  from { opacity: 0; transform: translateY(40px) scale(.96); filter: blur(6px); }
  to   { opacity: 1; transform: none; filter: blur(0); }
}
.aurefit-logo { display: flex; align-items: center; gap: .75rem; justify-content: center; }
.aurefit-logo-mark {
  width: 52px; height: 52px; border-radius: 16px; display: grid; place-items: center;
  background: linear-gradient(135deg, #34d399, #10b981 55%, #047857);
  box-shadow: 0 10px 30px rgba(16,185,129,.4);
  animation: logoPulse 3.2s ease-in-out infinite;
}
@keyframes logoPulse {
  0%,100% { box-shadow: 0 10px 30px rgba(16,185,129,.35); }
  50%     { box-shadow: 0 10px 46px rgba(16,185,129,.7); }
}
.aurefit-wordmark { font-size: 1.85rem; font-weight: 800; letter-spacing: .02em; color: #f8fafc; line-height: 1; }
.aurefit-wordmark span { color: #34d399; }
.aurefit-tagline { text-align: center; font-size: .72rem; letter-spacing: .28em; text-transform: uppercase; color: #94a3b8; margin-top: .4rem; }
.aurefit-title { font-size: 1.6rem; font-weight: 700; color: #f1f5f9; text-align: center; margin-top: 1.6rem; }
.aurefit-subtitle { text-align: center; color: #94a3b8; font-size: .9rem; margin-top: .3rem; margin-bottom: 1.4rem; }

.aurefit-login-card .q-field__control {
  background: rgba(2,6,23,.55) !important; border-radius: 14px !important;
  transition: box-shadow .3s ease, background .3s ease;
}
.aurefit-login-card .q-field--focused .q-field__control {
  box-shadow: 0 0 0 2px rgba(16,185,129,.55), 0 0 26px rgba(16,185,129,.25) !important;
  background: rgba(2,6,23,.75) !important;
}
.aurefit-login-card .q-field__label, .aurefit-login-card .q-field__native { color: #e2e8f0 !important; }

.aurefit-login-btn {
  width: 100%; height: 52px; border-radius: 14px !important; font-weight: 700 !important;
  letter-spacing: .04em; color: #03150f !important;
  background: linear-gradient(120deg, #34d399, #10b981, #059669, #34d399) !important;
  background-size: 300% 100% !important;
  animation: gradientShift 6s ease infinite;
  box-shadow: 0 12px 30px rgba(16,185,129,.35);
  transition: transform .2s ease, box-shadow .25s ease;
}
.aurefit-login-btn:hover { transform: translateY(-2px); box-shadow: 0 18px 40px rgba(16,185,129,.5); }
.aurefit-login-btn:active { transform: scale(.98); }
@keyframes gradientShift {
  0%,100% { background-position: 0% 50%; }
  50%     { background-position: 100% 50%; }
}

.aurefit-demo-btn {
  flex: 1; border-radius: 14px !important; font-weight: 600 !important;
  transition: transform .2s ease, box-shadow .25s ease, border-color .25s ease;
  background: rgba(255,255,255,.03) !important;
}
.aurefit-demo-btn.violet-demo { border: 1px solid rgba(196,181,253,.45) !important; color: #c4b5fd !important; }
.aurefit-demo-btn.blue-demo { border: 1px solid rgba(147,197,253,.45) !important; color: #93c5fd !important; }
.aurefit-demo-btn:hover { transform: translateY(-2px); box-shadow: 0 10px 26px rgba(59,130,246,.25); }
.aurefit-demo-btn:active { transform: scale(.97); }

.aurefit-forgot { color: #6ee7b7; font-size: .85rem; cursor: pointer; text-decoration: none; }
.aurefit-forgot:hover { text-decoration: underline; color: #a7f3d0; }
.aurefit-remember .q-checkbox__label { color: #cbd5e1; font-size: .88rem; }

.aurefit-loader { display: none; }
.aurefit-login-btn.loading .aurefit-loader { display: inline-flex; }
.aurefit-login-btn.loading .aurefit-btn-text { opacity: .6; }

.aurefit-divider { display: flex; align-items: center; gap: .75rem; color: #64748b; font-size: .72rem;
  text-transform: uppercase; letter-spacing: .18em; margin: 1.5rem 0 .9rem; }
.aurefit-divider::before, .aurefit-divider::after { content: ""; flex: 1; height: 1px;
  background: linear-gradient(90deg, transparent, rgba(148,163,184,.35), transparent); }

.aurefit-theme-toggle { position: absolute; top: 16px; right: 16px; z-index: 3; color: #cbd5e1 !important; }

@media (max-width: 600px) {
  .aurefit-card { padding: 1.8rem 1.25rem; border-radius: 20px; }
  .aurefit-wordmark { font-size: 1.5rem; }
  .aurefit-title { font-size: 1.35rem; }
  .aurefit-demo-row { flex-direction: column; }
  .aurefit-shape.s3, .aurefit-float.f3 { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .aurefit-orb, .aurefit-particle, .aurefit-shape, .aurefit-float, .aurefit-beam,
  .aurefit-login-btn, .aurefit-logo-mark, .aurefit-card { animation: none !important; }
}
"""


def apply_theme():
    """Apply dark/light theme based on user preference (default dark)."""
    dark = app.storage.user.get("dark", True)
    ui.dark_mode().bind_value(app.storage.user, "dark")
    ui.add_head_html(f"<style>{CUSTOM_CSS}</style>")
    ui.add_head_html(f"<style>{LOGIN_CSS}</style>")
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


def _background():
    """Animated fitness-inspired backdrop: orbs, particles, shapes, light beam."""
    import random

    with ui.element("div").classes("aurefit-login-bg"):
        ui.element("div").classes("aurefit-orb o1")
        ui.element("div").classes("aurefit-orb o2")
        ui.element("div").classes("aurefit-orb o3")
        ui.element("div").classes("aurefit-beam")
        for i in range(26):
            left = random.randint(0, 100)
            delay = random.uniform(0, 14)
            duration = random.uniform(10, 22)
            size = random.choice([3, 4, 5])
            ui.element("div").classes("aurefit-particle").style(
                f"left:{left}%; bottom:-10px; animation-delay:-{delay:.2f}s; "
                f"animation-duration:{duration:.2f}s; width:{size}px; height:{size}px;")
        for cls in ("s1", "s2", "s3", "s4"):
            ui.element("div").classes(f"aurefit-shape {cls}")
        for cls, icon in (("f1", "fitness_center"), ("f2", "directions_run"), ("f3", "sports_gymnastics")):
            ui.icon(icon, size="34px").classes(f"aurefit-float {cls}")


def _logo():
    with ui.column().classes("w-full items-center gap-0"):
        with ui.row().classes("aurefit-logo"):
            with ui.element("div").classes("aurefit-logo-mark"):
                ui.icon("bolt", size="30px").classes("text-slate-900")
            ui.html('<div class="aurefit-wordmark">Aure<span>Fit</span></div>')
        ui.html('<div class="aurefit-tagline">Premium Gym Management</div>')


@ui.page("/")
def root():
    ui.navigate.to("/login")


@ui.page("/login")
def login_page():
    apply_theme()
    ui.colors(primary="#10b981", secondary="#8b5cf6", accent="#3b82f6")
    ui.add_head_html(
        '<meta name="description" content="AureFit – Premium Gym Management Login">'
    )
    _background()

    def set_busy(busy: bool):
        btn_login.classes(remove="loading" if not busy else "", add="loading" if busy else "")
        btn_login.props(f"loading={'true' if busy else 'false'}")

    def do_login(username: str, password: str, *, remember: bool = False):
        """Authenticate against the database and redirect by role."""
        if not username.strip() or not password:
            ui.notify("Please enter your username and password", type="warning",
                      position="top", classes="aurefit-toast")
            return
        set_busy(True)
        user = db.authenticate(username, password)
        if not user:
            set_busy(False)
            ui.notify("Invalid username or password", type="negative",
                      position="top", classes="aurefit-toast")
            return
        _login_user(user, remember)

    def _login_user(user: dict, remember: bool):
        if user["role"] == "gym_owner":
            gym = db.get_gym(user["gym_id"])
            state = db.gym_subscription_state(gym)
            if state in ("Suspended", "Expired"):
                set_busy(False)
                app.storage.user["user"] = None
                ui.navigate.to("/locked")
                return
        app.storage.user["user"] = {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
            "gym_id": user["gym_id"],
        }
        if remember:
            app.storage.user["remember_username"] = user["username"]
        else:
            app.storage.user.pop("remember_username", None)
        ui.notify("Welcome back! Redirecting…", type="positive",
                  position="top", classes="aurefit-toast")
        ui.navigate.to("/super-admin" if user["role"] == "super_admin" else "/gym-dashboard")

    def demo_login(kind: str):
        """Fill the correct demo credentials, then log in instantly."""
        u, p = DEMO_CREDENTIALS["super" if kind == "super" else "gym"]
        username.value = u
        password.value = p
        do_login(u, p, remember=False)

    with ui.column().classes("absolute-center items-center w-full px-4 z-10"):
        with ui.card().classes("aurefit-card aurefit-login-card"):
            ui.button(icon="dark_mode", on_click=lambda: app.storage.user.update(
                dark=not app.storage.user.get("dark", True))) \
                .props("flat round").classes("aurefit-theme-toggle")
            _logo()
            ui.html('<div class="aurefit-title">Welcome Back!</div>')
            ui.html('<div class="aurefit-subtitle">Your fitness management starts here.</div>')

            username = ui.input("Username") \
                .props("outlined dense standout=bg-slate-900 input-class=text-slate-100") \
                .classes("w-full")
            username.props("prepend-icon=person")
            username.value = app.storage.user.get("remember_username", "")

            password = ui.input("Password", password=True, password_toggle_button=True) \
                .props("outlined dense input-class=text-slate-100").classes("w-full mt-3")
            password.props("prepend-icon=lock")

            with ui.row().classes("w-full items-center justify-between mt-2 no-wrap"):
                remember = ui.checkbox("Remember Me", value=bool(app.storage.user.get("remember_username"))) \
                    .classes("aurefit-remember")
                ui.html('<span class="aurefit-forgot" '
                        'onclick="this.dispatchEvent(new CustomEvent(\'forgot\',{bubbles:true}))">'
                        'Forgot Password?</span>')

            def forgot():
                ui.notify("Password reset is handled by your AureFit administrator. "
                          "Please contact support.", type="info", position="top",
                          classes="aurefit-toast")

            ui.element("div").on("forgot", forgot).classes("hidden")

            btn_login = ui.button(on_click=lambda: do_login(username.value, password.value,
                                                            remember=remember.value)) \
                .props("unelevated no-caps").classes("aurefit-login-btn mt-5")
            with btn_login:
                ui.html('<span class="aurefit-btn-text">Login</span>')
                ui.spinner(size="18px", color="#03150f").classes("aurefit-loader ml-2")

            password.on("keydown.enter", lambda: do_login(username.value, password.value,
                                                          remember=remember.value))
            username.on("keydown.enter", lambda: do_login(username.value, password.value,
                                                          remember=remember.value))

            ui.html('<div class="aurefit-divider">Quick demo access</div>')
            with ui.row().classes("w-full gap-3 aurefit-demo-row no-wrap"):
                ui.button("Super Admin Demo", icon="admin_panel_settings",
                          on_click=lambda: demo_login("super")) \
                    .props("outline no-caps").classes("aurefit-demo-btn violet-demo")
                ui.button("Gym Owner Demo", icon="fitness_center",
                          on_click=lambda: demo_login("gym")) \
                    .props("outline no-caps").classes("aurefit-demo-btn blue-demo")


@ui.page("/locked")
def locked_page():
    apply_theme()
    _background()
    with ui.column().classes("absolute-center items-center fade-slide text-center px-6 z-10"):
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
    title="AureFit – Premium Gym Management",
    storage_secret="change-me-in-production",
    port=8080,
    reload=False,
)