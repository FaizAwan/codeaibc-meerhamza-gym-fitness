"""Super Admin portal: platform overview, gym management, billing, announcements."""
from datetime import date, timedelta
from urllib.parse import quote

from nicegui import app, ui

import database as db


def _layout(active: str):
    """Shared sidebar + header for the super admin portal."""
    ui.colors(primary="#10b981", secondary="#8b5cf6", accent="#3b82f6")
    with ui.header().classes("items-center justify-between px-6 py-3 bg-slate-900 text-white"):
        ui.label("GymSaaS · Platform Admin").classes("text-lg font-semibold")
        with ui.row().classes("items-center gap-2"):
            ui.button(icon="dark_mode", on_click=lambda: app.storage.user.update(
                dark=not app.storage.user.get("dark", True))).props("flat round color=white")
            ui.button("Logout", on_click=lambda: ui.navigate.to("/logout")) \
                .props("flat color=white")
    with ui.left_drawer(value=True).classes("bg-slate-950 text-white p-4"):
        tabs = [
            ("Overview", "dashboard", "/super-admin"),
            ("Gyms", "fitness_center", "/super-admin?tab=gyms"),
            ("Billing", "payments", "/super-admin?tab=billing"),
            ("Announcements", "campaign", "/super-admin?tab=announce"),
        ]
        for label, icon, href in tabs:
            key = label.lower()
            cls = "w-full justify-start rounded-lg"
            if active == key:
                cls += " bg-emerald-600/30 text-emerald-300"
            ui.button(label, icon=icon, on_click=lambda h=href: ui.navigate.to(h)) \
                .props("flat no-caps align=left").classes(cls)


def build_super_admin_page():
    """Build the super admin page with tab switching via query string."""
    tab = ui.context.client.request.query_params.get("tab", "overview")
    active_map = {"overview": "overview", "gyms": "gyms", "billing": "billing", "announce": "announcements"}
    _layout(active_map.get(tab, "overview"))
    with ui.column().classes("w-full p-6 fade-slide gap-6"):
        if tab == "gyms":
            _gyms_section()
        elif tab == "billing":
            _billing_section()
        elif tab == "announce":
            _announcement_section()
        else:
            _overview_section()


def _kpi(title: str, value, icon: str, color: str):
    with ui.card().classes("p-5 hover-lift flex-1 min-w-[180px]"):
        with ui.row().classes("items-center justify-between w-full"):
            ui.label(title).classes("text-sm opacity-70")
            ui.icon(icon).classes(color)
        ui.label(str(value)).classes("text-3xl font-bold kpi-value mt-2")


def _overview_section():
    stats = db.platform_stats()
    ui.label("Platform Overview").classes("text-2xl font-bold")
    with ui.row().classes("w-full gap-4"):
        _kpi("Registered Gyms", stats["total_gyms"], "store", "emerald")
        _kpi("Active Gyms", stats["active_gyms"], "check_circle", "emerald")
        _kpi("Suspended / Expired", stats["inactive_gyms"], "block", "violet")
        _kpi("SaaS Revenue (PKR/mo)", f"{stats['revenue']:,.0f}", "payments", "blue")
        _kpi("Members Across Gyms", stats["members"], "groups", "emerald")

    ui.label("SaaS Revenue & Gym Growth").classes("text-lg font-semibold mt-4")
    gyms = db.list_gyms()
    names = [g["name"] for g in gyms]
    fees = [g["software_fee"] for g in gyms]
    members = [db.count_members(g["id"]) for g in gyms]
    ui.echart({
        "tooltip": {"trigger": "axis"},
        "legend": {"data": ["Software Fee", "Members"]},
        "xAxis": {"type": "category", "data": names},
        "yAxis": [{"type": "value", "name": "PKR"}, {"type": "value", "name": "Members"}],
        "series": [
            {"name": "Software Fee", "type": "bar", "data": fees, "itemStyle": {"color": "#10b981"}},
            {"name": "Members", "type": "line", "yAxisIndex": 1, "data": members,
             "itemStyle": {"color": "#8b5cf6"}},
        ],
    }).classes("w-full h-72 hover-lift")


def _gyms_section():
    ui.label("Manage Gyms").classes("text-2xl font-bold")
    with ui.row().classes("gap-2"):
        ui.button("Add New Gym", icon="add", on_click=lambda: _gym_dialog(None)) \
            .props("unelevated color=primary")
    _gym_table_container = ui.column().classes("w-full")

    def refresh():
        _gym_table_container.clear()
        with _gym_table_container:
            gyms = db.list_gyms()
            for g in gyms:
                _gym_row(g, refresh)
    refresh()


def _gym_row(g: dict, refresh):
    state = db.gym_subscription_state(g)
    color = {"Active": "positive", "Expiring Soon": "warning",
             "Expired": "negative", "Suspended": "negative"}.get(state, "grey")
    with ui.card().classes("w-full p-4 hover-lift mb-2"):
        with ui.row().classes("items-center justify-between w-full"):
            with ui.column().classes("gap-0"):
                ui.label(g["name"]).classes("font-semibold text-lg")
                ui.label(f"{g['owner_name']} · {g['city']} · {g['plan']} · "
                         f"Limit {g['max_members']} · Expires {g['expiry_date']}") \
                    .classes("text-xs opacity-70")
            ui.badge(state, color=color)

        with ui.row().classes("gap-2 mt-3 flex-wrap"):
            def set_status(s):
                db.set_gym_status(g["id"], s)
                ui.notify(f"{g['name']} set to {s}", type="positive")
                refresh()

            def extend():
                new_exp = db.extend_gym(g["id"], 30)
                ui.notify(f"Extended to {new_exp}", type="positive")
                refresh()

            ui.button("Activate", icon="play_arrow", on_click=lambda: set_status("Active")) \
                .props("outline color=positive size=sm")
            ui.button("Suspend (Lock)", icon="lock", on_click=lambda: set_status("Suspended")) \
                .props("outline color=negative size=sm")
            ui.button("+30 Days", icon="event", on_click=extend).props("outline color=primary size=sm")
            ui.button("Edit", icon="edit", on_click=lambda: _gym_dialog(g, refresh)) \
                .props("outline color=secondary size=sm")
            ui.button("Reset Password", icon="key", on_click=lambda: _reset_pw_dialog(g)) \
                .props("outline size=sm")
            ui.button("Login as Gym", icon="visibility",
                      on_click=lambda: _impersonate(g)).props("outline color=accent size=sm")
            ui.button("Delete", icon="delete", on_click=lambda: _confirm_delete(g, refresh)) \
                .props("flat color=negative size=sm")


def _impersonate(g: dict):
    owner = db.get_gym_owner_user(g["id"])
    app.storage.user["user"] = {
        "id": owner["id"], "username": owner["username"],
        "role": "gym_owner", "gym_id": g["id"], "impersonated": True,
    }
    ui.notify(f"Now viewing {g['name']} as support", type="info")
    ui.navigate.to("/gym-dashboard")


def _gym_dialog(gym, refresh=None):
    is_new = gym is None
    with ui.dialog() as dlg, ui.card().classes("w-[560px] max-w-full fade-slide"):
        ui.label("Add New Gym" if is_new else "Edit Gym").classes("text-xl font-bold")
        name = ui.input("Gym Name", value="" if is_new else gym["name"]).classes("w-full")
        owner = ui.input("Owner Name", value="" if is_new else gym["owner_name"]).classes("w-full")
        with ui.row().classes("w-full"):
            city = ui.input("City", value="" if is_new else gym["city"]).classes("flex-1")
            phone = ui.input("Phone / WhatsApp (e.g. 923001112233)",
                             value="" if is_new else gym["phone"]).classes("flex-1")
        with ui.row().classes("w-full"):
            plan = ui.select(["Basic", "Pro", "Enterprise"], label="Plan",
                             value="Basic" if is_new else gym["plan"]).classes("flex-1")
            fee = ui.number("Monthly Software Fee (PKR)",
                            value=2500 if is_new else gym["software_fee"]).classes("flex-1")
        with ui.row().classes("w-full"):
            maxm = ui.number("Max Member Limit", value=60 if is_new else gym["max_members"]).classes("flex-1")
            exp = ui.input("Subscription Expiry (YYYY-MM-DD)",
                           value=(date.today() + timedelta(days=30)).isoformat() if is_new else gym["expiry_date"]) \
                .classes("flex-1")
        if is_new:
            uname = ui.input("Login Username").classes("w-full")
            pwd = ui.input("Login Password", password=True).classes("w-full")

        def save():
            try:
                date.fromisoformat(exp.value)
            except (ValueError, TypeError):
                ui.notify("Expiry date must be YYYY-MM-DD", type="negative")
                return
            if not name.value or not owner.value:
                ui.notify("Gym name and owner are required", type="negative")
                return
            data = {
                "name": name.value, "owner_name": owner.value, "city": city.value,
                "phone": phone.value, "plan": plan.value, "software_fee": float(fee.value or 0),
                "max_members": int(maxm.value or 0), "expiry_date": exp.value,
            }
            if is_new:
                if not uname.value or not pwd.value:
                    ui.notify("Username and password are required", type="negative")
                    return
                try:
                    db.create_gym(data, uname.value.strip(), pwd.value)
                except Exception:
                    ui.notify("Username already exists", type="negative")
                    return
                ui.notify("Gym created", type="positive")
            else:
                db.update_gym(gym["id"], data)
                ui.notify("Gym updated", type="positive")
            dlg.close()
            if refresh:
                refresh()
            else:
                ui.navigate.to("/super-admin?tab=gyms")

        with ui.row().classes("justify-end w-full mt-4"):
            ui.button("Cancel", on_click=dlg.close).props("flat")
            ui.button("Save", on_click=save).props("unelevated color=primary")
    dlg.open()


def _reset_pw_dialog(gym):
    with ui.dialog() as dlg, ui.card().classes("w-96 fade-slide"):
        ui.label(f"Reset password · {gym['name']}").classes("font-bold")
        pwd = ui.input("New password", password=True).classes("w-full")

        def do_reset():
            if not pwd.value:
                ui.notify("Enter a password", type="negative")
                return
            db.set_user_password(gym["id"], pwd.value)
            ui.notify("Password updated", type="positive")
            dlg.close()

        ui.button("Update", on_click=do_reset).props("unelevated color=primary")
    dlg.open()


def _confirm_delete(gym, refresh):
    with ui.dialog() as dlg, ui.card().classes("fade-slide"):
        ui.label(f"Delete {gym['name']}? This removes all its data.")

        def do_delete():
            db.delete_gym(gym["id"])
            ui.notify("Gym deleted", type="warning")
            dlg.close()
            refresh()

        with ui.row():
            ui.button("Cancel", on_click=dlg.close).props("flat")
            ui.button("Delete", on_click=do_delete).props("unelevated color=negative")
    dlg.open()


def _billing_section():
    ui.label("SaaS Billing & Subscription Tracker").classes("text-2xl font-bold")
    gyms = db.list_gyms()
    rows = []
    for g in gyms:
        rows.append({
            "name": g["name"], "owner": g["owner_name"], "fee": f"PKR {g['software_fee']:,.0f}",
            "paid": "Paid" if g["software_paid"] else "Overdue",
            "expiry": g["expiry_date"], "gym_id": g["id"],
        })
    cols = [
        {"name": "name", "label": "Gym", "field": "name", "align": "left"},
        {"name": "owner", "label": "Owner", "field": "owner", "align": "left"},
        {"name": "fee", "label": "Monthly Fee", "field": "fee"},
        {"name": "paid", "label": "Status", "field": "paid"},
        {"name": "expiry", "label": "Expiry", "field": "expiry"},
    ]
    ui.table(columns=cols, rows=rows, row_key="gym_id").classes("w-full hover-lift")

    ui.label("Actions").classes("text-lg font-semibold mt-4")
    for g in gyms:
        with ui.card().classes("w-full p-4 hover-lift"):
            with ui.row().classes("items-center justify-between w-full"):
                ui.label(f"{g['name']} · {'Paid' if g['software_paid'] else 'Overdue'}")
                with ui.row().classes("gap-2"):
                    def toggle(gid=g["id"], paid=g["software_paid"]):
                        db.set_software_paid(gid, not paid)
                        ui.navigate.to("/super-admin?tab=billing")
                    ui.button("Mark Paid / Unpaid", on_click=toggle).props("outline size=sm")
                    msg = (f"Assalam o Alaikum {g['owner_name']}, your GymSaaS subscription "
                           f"fee of PKR {g['software_fee']:,.0f} is due. Kindly pay to avoid "
                           f"service interruption. Thank you!")
                    url = f"https://wa.me/{g['phone']}?text={quote(msg)}"
                    ui.button("Send WhatsApp Reminder", icon="chat",
                              on_click=lambda u=url: ui.navigate.to(u, new_tab=True)) \
                        .props("unelevated color=positive size=sm")


def _announcement_section():
    ui.label("Global Announcements").classes("text-2xl font-bold")
    current = db.get_active_announcement()
    with ui.card().classes("w-full p-5 hover-lift"):
        ui.label("Post a new announcement (shown on all gym dashboards)").classes("opacity-70")
        msg = ui.textarea("Message", value=current["message"] if current else "").classes("w-full")

        def publish():
            if not msg.value.strip():
                ui.notify("Message cannot be empty", type="negative")
                return
            db.save_announcement(msg.value.strip())
            ui.notify("Announcement published", type="positive")
            ui.navigate.to("/super-admin?tab=announce")

        ui.button("Publish Banner", icon="campaign", on_click=publish) \
            .props("unelevated color=primary")

    ui.label("History").classes("text-lg font-semibold mt-4")
    for a in db.list_announcements():
        with ui.card().classes("w-full p-4 mb-2"):
            with ui.row().classes("items-center justify-between w-full"):
                ui.label(a["message"]).classes("flex-1")
                state = "Live" if a["enabled"] else "Disabled"
                ui.badge(state, color="positive" if a["enabled"] else "grey")
                ui.button("Toggle", on_click=lambda aid=a["id"], en=a["enabled"]: (
                    db.set_announcement_enabled(aid, not en),
                    ui.navigate.to("/super-admin?tab=announce"),
                )).props("outline size=sm")