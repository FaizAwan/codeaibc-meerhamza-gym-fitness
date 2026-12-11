"""Reusable UI building blocks: layout, KPI cards, badges, dialogs, toasts."""
from nicegui import app, ui

STATUS_COLORS = {
    "Active": "positive", "Paid": "positive", "Expiring Soon": "warning",
    "Due Soon": "warning", "Pending": "warning", "Expired": "negative",
    "Overdue": "negative", "Suspended": "negative", "Live": "positive",
    "Disabled": "grey",
}


def apply_theme():
    """Dark is the default. Honors the saved preference. Brand: AureFit."""
    ui.dark_mode().bind_value(app.storage.user, "dark")
    ui.colors(primary="#34D399", secondary="#A78BFA", accent="#38BDF8")
    ui.add_head_html('<link rel="stylesheet" href="/static/styles.css">')


def theme_toggle():
    ui.button(icon="dark_mode", on_click=lambda: app.storage.user.update(
        dark=not app.storage.user.get("dark", True))).props("flat round").classes("text-gray-300")


def status_badge(text: str):
    ui.badge(text, color=STATUS_COLORS.get(text, "grey")).classes("text-xs")


def kpi_card(title: str, value, icon: str, accent: str = "text-emerald-400"):
    with ui.card().classes("kpi-card p-5 flex-1 min-w-[180px] fade-slide"):
        with ui.row().classes("items-center justify-between w-full"):
            ui.label(title).classes("text-sm text-gray-400")
            ui.icon(icon).classes(accent)
        ui.label(str(value)).classes("text-3xl font-bold mt-2 kpi-value")


def empty_state(message: str, icon: str = "inbox"):
    with ui.column().classes("items-center w-full py-10 text-gray-400 fade-slide"):
        ui.icon(icon, size="48px")
        ui.label(message)


def confirm_dialog(message: str, on_confirm, confirm_label: str = "Confirm", color: str = "negative"):
    with ui.dialog() as dlg, ui.card().classes("modal-card fade-slide min-w-[320px]"):
        ui.label(message).classes("text-base")
        with ui.row().classes("justify-end w-full gap-2 mt-4"):
            ui.button("Cancel", on_click=dlg.close).props("flat")
            ui.button(confirm_label, on_click=lambda: (on_confirm(), dlg.close())) \
                .props(f"unelevated color={color}")
    dlg.open()


def notify_ok(msg: str):
    ui.notify(msg, type="positive", position="top-right", classes="toast")


def notify_err(msg: str):
    ui.notify(msg, type="negative", position="top-right", classes="toast")


def whatsapp_link(phone: str, text: str) -> str:
    from urllib.parse import quote
    return f"https://wa.me/{phone}?text={quote(text)}"


def page_shell(title: str, nav_items, active: str, header_right=None):
    """Sidebar + header shell used by both portals. Header shows the AureFit brand."""
    with ui.header().classes("items-center justify-between px-6 py-3 bg-slate-900 text-white shadow-md"):
        with ui.row().classes("items-center gap-3"):
            ui.icon("bolt", size="26px").classes("text-emerald-400")
            ui.label(f"AureFit · {title}" if title else "AureFit").classes("text-lg font-semibold tracking-wide")
        with ui.row().classes("items-center gap-2"):
            if header_right:
                header_right()
            theme_toggle()
            ui.button("Logout", icon="logout", on_click=lambda: ui.navigate.to("/logout")) \
                .props("flat color=white no-caps")
    with ui.left_drawer(value=True).classes("bg-slate-950 text-gray-200 p-3 border-r border-slate-800"):
        for label, icon, href in nav_items:
            key = href
            cls = "nav-link w-full justify-start rounded-lg"
            if active == key:
                cls += " nav-active"
            ui.button(label, icon=icon, on_click=lambda h=href: ui.navigate.to(h)) \
                .props("flat no-caps align=left").classes(cls)