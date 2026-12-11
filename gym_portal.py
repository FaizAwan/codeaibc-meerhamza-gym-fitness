"""Gym Owner portal: dashboard, member management, fees, WhatsApp, check-ins."""
from datetime import date, timedelta
from urllib.parse import quote

from nicegui import app, ui

import database as db


def _receipt_text(gym: dict, member: dict, amount: float, new_due: str) -> str:
    return (
        f"*{gym['name']} - Payment Receipt*\n"
        f"Member: {member['name']}\n"
        f"Plan: {member['plan']}\n"
        f"Amount Paid: PKR {amount:,.0f}\n"
        f"Paid On: {date.today().isoformat()}\n"
        f"Next Due Date: {new_due}\n"
        f"Thank you for training with us!"
    )


def _reminder_text(gym: dict, member: dict) -> str:
    return (
        f"Assalam o Alaikum {member['name']}, this is {gym['name']}. "
        f"Your fee of PKR {member['fee']:,.0f} is due on {member['due_date']}. "
        f"Kindly pay at your earliest convenience. Shukriya!"
    )


def _wa_link(phone: str, text: str) -> str:
    return f"https://wa.me/{phone}?text={quote(text)}"


def build_gym_dashboard_page(user: dict):
    """Render the gym owner dashboard for the logged-in gym."""
    gym = db.get_gym(user["gym_id"])
    ui.colors(primary="#10b981", secondary="#8b5cf6", accent="#3b82f6")

    with ui.header().classes("items-center justify-between px-6 py-3 bg-slate-900 text-white"):
        ui.label(f"{gym['name']} · Dashboard").classes("text-lg font-semibold")
        with ui.row().classes("items-center gap-2"):
            ui.button(icon="dark_mode", on_click=lambda: app.storage.user.update(
                dark=not app.storage.user.get("dark", True))).props("flat round color=white")
            if user.get("impersonated"):
                ui.button("Exit Support View", on_click=lambda: _exit_impersonation()) \
                    .props("unelevated color=warning size=sm")
            else:
                ui.button("Logout", on_click=lambda: ui.navigate.to("/logout")) \
                    .props("flat color=white")

    with ui.column().classes("w-full p-6 gap-6 fade-slide"):
        _announcement_banner()
        _subscription_badge(gym)
        _kpi_row(gym)
        with ui.tabs().classes("w-full") as tabs:
            t_dash = ui.tab("Overview", icon="insights")
            t_mem = ui.tab("Members", icon="groups")
            t_pay = ui.tab("Payments", icon="receipt_long")
            t_att = ui.tab("Check-In", icon="how_to_reg")
        with ui.tab_panels(tabs, value=t_dash).classes("w-full bg-transparent"):
            with ui.tab_panel(t_dash):
                _overview_panel(gym)
            with ui.tab_panel(t_mem):
                _members_panel(gym)
            with ui.tab_panel(t_pay):
                _payments_panel(gym)
            with ui.tab_panel(t_att):
                _checkin_panel(gym)


def _exit_impersonation():
    app.storage.user["user"] = None
    ui.navigate.to("/super-admin")


def _announcement_banner():
    ann = db.get_active_announcement()
    if ann:
        with ui.card().classes("w-full p-4 hover-lift border-l-4 border-violet-500 fade-slide"):
            with ui.row().classes("items-center gap-3"):
                ui.icon("campaign", size="28px").classes("violet")
                ui.label(ann["message"]).classes("flex-1")


def _subscription_badge(gym: dict):
    state = db.gym_subscription_state(gym)
    color = {"Active": "positive", "Expiring Soon": "warning"}.get(state, "negative")
    with ui.row().classes("items-center gap-3"):
        ui.label("Software subscription:").classes("opacity-70")
        ui.badge(f"{state} · expires {gym['expiry_date']}", color=color).classes("text-sm")


def _kpi(title: str, value, icon: str, color: str):
    with ui.card().classes("p-5 hover-lift flex-1 min-w-[180px]"):
        with ui.row().classes("items-center justify-between w-full"):
            ui.label(title).classes("text-sm opacity-70")
            ui.icon(icon).classes(color)
        ui.label(str(value)).classes("text-3xl font-bold kpi-value mt-2")


def _kpi_row(gym: dict):
    members = db.list_members(gym["id"])
    active = len(members)
    collected = db.monthly_collected(gym["id"])
    overdue = [m for m in members if db.member_status(m) == "Overdue"]
    pending_amount = sum(m["fee"] for m in overdue)
    checkins = len(db.todays_checkins(gym["id"]))
    with ui.row().classes("w-full gap-4"):
        _kpi("Active Members", active, "groups", "emerald")
        _kpi("Collected (This Month)", f"PKR {collected:,.0f}", "payments", "emerald")
        _kpi("Pending / Overdue", f"PKR {pending_amount:,.0f}", "warning", "violet")
        _kpi("Today's Check-ins", checkins, "how_to_reg", "blue")


def _overview_panel(gym: dict):
    members = db.list_members(gym["id"])
    collected = db.monthly_collected(gym["id"])
    pending = sum(m["fee"] for m in members if db.member_status(m) == "Overdue")
    ui.label("Monthly Fee Collection vs Pending Dues").classes("text-lg font-semibold")
    ui.echart({
        "tooltip": {"trigger": "item"},
        "series": [{
            "type": "pie", "radius": ["45%", "70%"],
            "data": [
                {"value": collected, "name": "Collected", "itemStyle": {"color": "#10b981"}},
                {"value": pending, "name": "Pending", "itemStyle": {"color": "#8b5cf6"}},
            ],
        }],
    }).classes("w-full h-72 hover-lift")

    ui.label("Expiring Soon / Overdue Members").classes("text-lg font-semibold mt-4")
    flagged = [m for m in members if db.member_status(m) in ("Overdue", "Due Soon")]
    if not flagged:
        ui.label("Everyone is up to date. Great work!").classes("opacity-70")
    for m in sorted(flagged, key=lambda x: x["due_date"]):
        status = db.member_status(m)
        with ui.card().classes("w-full p-3 hover-lift"):
            with ui.row().classes("items-center justify-between w-full"):
                ui.label(m["name"]).classes("font-medium")
                ui.label(f"Due {m['due_date']}").classes("opacity-70 text-sm")
                ui.badge(status, color="negative" if status == "Overdue" else "warning")
                ui.button("Send Reminder", icon="chat", on_click=lambda mm=m: ui.navigate.to(
                    _wa_link(mm["phone"], _reminder_text(gym, mm)), new_tab=True)) \
                    .props("outline size=sm color=positive")


def _members_panel(gym: dict):
    state = {"search": ""}
    container = ui.column().classes("w-full gap-2")

    def refresh():
        container.clear()
        with container:
            count = db.count_members(gym["id"])
            limit = gym["max_members"]
            ui.label(f"Members: {count} / {limit}").classes("opacity-70 text-sm")
            members = db.list_members(gym["id"], state["search"])
            if not members:
                ui.label("No members found.").classes("opacity-70")
            for m in members:
                _member_row(gym, m, refresh)

    with ui.row().classes("w-full items-center justify-between gap-2"):
        search = ui.input("Search by name or phone").props("outlined dense clearable").classes("flex-1")
        search.on("update:model-value", lambda e: (state.update(search=e.args or ""), refresh()))
        ui.button("Add Member", icon="person_add", on_click=lambda: _member_dialog(gym, None, refresh)) \
            .props("unelevated color=primary")
    refresh()


def _member_row(gym: dict, m: dict, refresh):
    status = db.member_status(m)
    color = {"Paid": "positive", "Due Soon": "warning", "Overdue": "negative"}[status]
    with ui.card().classes("w-full p-4 hover-lift"):
        with ui.row().classes("items-center justify-between w-full"):
            with ui.column().classes("gap-0"):
                ui.label(m["name"]).classes("font-semibold")
                ui.label(f"{m['phone']} · {m['plan']} · PKR {m['fee']:,.0f} · "
                         f"Join {m['join_date']} · Due {m['due_date']}").classes("text-xs opacity-70")
            ui.badge(status, color=color)
        with ui.row().classes("gap-2 mt-2 flex-wrap"):
            ui.button("Mark as Paid", icon="done", on_click=lambda: _mark_paid(gym, m, refresh)) \
                .props("unelevated color=positive size=sm")
            ui.button("Check In", icon="login", on_click=lambda: (
                db.check_in(gym["id"], m["id"]),
                ui.notify(f"{m['name']} checked in", type="positive"),
                refresh(),
            )).props("outline size=sm")
            ui.button("Fee Reminder", icon="chat", on_click=lambda: ui.navigate.to(
                _wa_link(m["phone"], _reminder_text(gym, m)), new_tab=True)) \
                .props("outline color=positive size=sm")
            ui.button("Edit", icon="edit", on_click=lambda: _member_dialog(gym, m, refresh)) \
                .props("outline size=sm")
            ui.button("Delete", icon="delete", on_click=lambda: _confirm_delete_member(gym, m, refresh)) \
                .props("flat color=negative size=sm")


def _mark_paid(gym: dict, m: dict, refresh):
    new_due = db.record_payment(gym["id"], m["id"], m["fee"])
    member = db.get_member(m["id"], gym["id"])
    receipt = _receipt_text(gym, member, m["fee"], new_due)
    ui.notify(f"Payment logged. Next due {new_due}", type="positive")
    with ui.dialog() as dlg, ui.card().classes("w-[420px] max-w-full fade-slide"):
        ui.label("Digital Receipt").classes("text-xl font-bold")
        ui.html(f"<pre class='whitespace-pre-wrap text-sm'>{receipt}</pre>")
        with ui.row().classes("justify-end w-full gap-2"):
            ui.button("Close", on_click=dlg.close).props("flat")
            ui.button("Send Receipt", icon="chat", on_click=lambda: ui.navigate.to(
                _wa_link(m["phone"], receipt), new_tab=True)) \
                .props("unelevated color=positive")
    dlg.open()
    refresh()


def _member_dialog(gym: dict, member, refresh):
    is_new = member is None
    today = date.today()
    with ui.dialog() as dlg, ui.card().classes("w-[520px] max-w-full fade-slide"):
        ui.label("Add Member" if is_new else "Edit Member").classes("text-xl font-bold")
        name = ui.input("Full Name", value="" if is_new else member["name"]).classes("w-full")
        phone = ui.input("Phone / WhatsApp (e.g. 923001234567)",
                         value="" if is_new else member["phone"]).classes("w-full")
        with ui.row().classes("w-full"):
            plan = ui.select(["Monthly", "Quarterly", "Annual"], label="Plan",
                             value="Monthly" if is_new else member["plan"]).classes("flex-1")
            fee = ui.number("Fee (PKR)", value=3000 if is_new else member["fee"]).classes("flex-1")
        with ui.row().classes("w-full"):
            join = ui.input("Join Date (YYYY-MM-DD)",
                            value=today.isoformat() if is_new else member["join_date"]).classes("flex-1")
            due = ui.input("Due Date (YYYY-MM-DD)",
                           value=(today + timedelta(days=30)).isoformat() if is_new else member["due_date"]) \
                .classes("flex-1")

        def save():
            if not name.value.strip() or not phone.value.strip():
                ui.notify("Name and phone are required", type="negative")
                return
            try:
                date.fromisoformat(join.value)
                date.fromisoformat(due.value)
            except (ValueError, TypeError):
                ui.notify("Dates must be YYYY-MM-DD", type="negative")
                return
            data = {
                "name": name.value.strip(), "phone": phone.value.strip(), "plan": plan.value,
                "fee": float(fee.value or 0), "join_date": join.value, "due_date": due.value,
            }
            if is_new:
                if db.count_members(gym["id"]) >= gym["max_members"]:
                    ui.notify("Member limit reached. Contact support to upgrade.", type="negative")
                    return
                db.add_member(gym["id"], data)
                ui.notify("Member added", type="positive")
            else:
                db.update_member(member["id"], gym["id"], data)
                ui.notify("Member updated", type="positive")
            dlg.close()
            refresh()

        with ui.row().classes("justify-end w-full mt-4"):
            ui.button("Cancel", on_click=dlg.close).props("flat")
            ui.button("Save", on_click=save).props("unelevated color=primary")
    dlg.open()


def _confirm_delete_member(gym: dict, m: dict, refresh):
    with ui.dialog() as dlg, ui.card().classes("fade-slide"):
        ui.label(f"Delete member {m['name']}?")

        def do_delete():
            db.delete_member(m["id"], gym["id"])
            ui.notify("Member deleted", type="warning")
            dlg.close()
            refresh()

        with ui.row():
            ui.button("Cancel", on_click=dlg.close).props("flat")
            ui.button("Delete", on_click=do_delete).props("unelevated color=negative")
    dlg.open()


def _payments_panel(gym: dict):
    ui.label("Payment History").classes("text-lg font-semibold")
    rows = [{
        "id": p["id"], "member": p["member_name"],
        "amount": f"PKR {p['amount']:,.0f}", "paid_on": p["paid_on"],
    } for p in db.list_payments(gym["id"])]
    cols = [
        {"name": "member", "label": "Member", "field": "member", "align": "left"},
        {"name": "amount", "label": "Amount", "field": "amount"},
        {"name": "paid_on", "label": "Paid On", "field": "paid_on"},
    ]
    ui.table(columns=cols, rows=rows, row_key="id").classes("w-full hover-lift")


def _checkin_panel(gym: dict):
    ui.label("Quick Attendance Check-In").classes("text-lg font-semibold")
    members = db.list_members(gym["id"])
    options = {m["id"]: f"{m['name']} ({m['phone']})" for m in members}
    log_container = ui.column().classes("w-full gap-1 mt-4")

    def render_log():
        log_container.clear()
        with log_container:
            ui.label("Today's Check-in Log").classes("font-semibold")
            logs = db.todays_checkins(gym["id"])
            if not logs:
                ui.label("No check-ins yet today.").classes("opacity-70")
            for entry in logs:
                ui.label(f"{entry['checked_at'][11:16]} · {entry['name']}").classes("text-sm")

    picker = ui.select(options, label="Select member", with_input=True) \
        .props("outlined dense").classes("w-96")

    def do_check_in():
        if not picker.value:
            ui.notify("Pick a member first", type="negative")
            return
        db.check_in(gym["id"], picker.value)
        ui.notify("Checked in!", type="positive")
        render_log()

    ui.button("Check In", icon="how_to_reg", on_click=do_check_in).props("unelevated color=primary")
    render_log()