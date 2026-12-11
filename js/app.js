/* GymSaaS static preview: demo data lives in localStorage, no backend needed. */
(function () {
  "use strict";

  const STORE_KEY = "gymsaas_state_v1";
  const SESSION_KEY = "gymsaas_session_v1";
  const PLAN_DAYS = { Monthly: 30, Quarterly: 90, Annual: 365 };

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  // ---------- Helpers ----------
  const todayISO = () => new Date().toISOString().slice(0, 10);
  const addDays = (iso, days) => {
    const d = new Date(iso + "T00:00:00");
    d.setDate(d.getDate() + days);
    return d.toISOString().slice(0, 10);
  };
  const daysBetween = (a, b) =>
    Math.round((new Date(a + "T00:00:00") - new Date(b + "T00:00:00")) / 86400000);
  const pkr = (n) => "PKR " + Number(n || 0).toLocaleString("en-PK", { maximumFractionDigits: 0 });
  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const uid = () => Date.now() + Math.floor(Math.random() * 1000);

  function waLink(phone, text) {
    return `https://wa.me/${encodeURIComponent(phone)}?text=${encodeURIComponent(text)}`;
  }

  // ---------- State ----------
  function seedState() {
    const t = todayISO();
    const gyms = [
      { id: 1, name: "FitZone Fitness", owner_name: "Ali Raza", city: "Karachi", phone: "923001112233",
        plan: "Pro", software_fee: 5000, max_members: 100, status: "Active",
        expiry_date: addDays(t, 120), software_paid: true, username: "fitzone" },
      { id: 2, name: "Elite Fitness Club", owner_name: "Bilal Khan", city: "Lahore", phone: "923214445566",
        plan: "Enterprise", software_fee: 12000, max_members: 300, status: "Active",
        expiry_date: addDays(t, 200), software_paid: true, username: "elite" },
      { id: 3, name: "PowerHouse Gym", owner_name: "Usman Ali", city: "Hyderabad", phone: "923335557788",
        plan: "Basic", software_fee: 2500, max_members: 60, status: "Active",
        expiry_date: addDays(t, 4), software_paid: false, username: "powerhouse" },
    ];
    const members = [
      { id: 101, gym_id: 1, name: "Hamza Sheikh", phone: "923011234567", plan: "Monthly", fee: 3000, join_date: addDays(t, -60), due_date: addDays(t, -5) },
      { id: 102, gym_id: 1, name: "Ayesha Noor", phone: "923027654321", plan: "Quarterly", fee: 7500, join_date: addDays(t, -60), due_date: addDays(t, 20) },
      { id: 103, gym_id: 1, name: "Saad Malik", phone: "923041112222", plan: "Monthly", fee: 3000, join_date: addDays(t, -60), due_date: addDays(t, 2) },
      { id: 104, gym_id: 1, name: "Omar Farooq", phone: "923061239876", plan: "Monthly", fee: 3000, join_date: addDays(t, -60), due_date: addDays(t, -12) },
      { id: 201, gym_id: 2, name: "Faisal Hussain", phone: "923111234000", plan: "Annual", fee: 36000, join_date: addDays(t, -60), due_date: addDays(t, 150) },
      { id: 202, gym_id: 2, name: "Rabia Anwar", phone: "923122345111", plan: "Monthly", fee: 4000, join_date: addDays(t, -60), due_date: addDays(t, 10) },
      { id: 301, gym_id: 3, name: "Waqar Hassan", phone: "923211112222", plan: "Monthly", fee: 2500, join_date: addDays(t, -60), due_date: addDays(t, -8) },
      { id: 302, gym_id: 3, name: "Mehwish Tariq", phone: "923222223333", plan: "Monthly", fee: 2500, join_date: addDays(t, -60), due_date: addDays(t, 12) },
    ];
    return {
      users: [
        { username: "admin", password: "admin123", role: "super_admin", gym_id: null },
        { username: "iron", password: "gym123", role: "gym_owner", gym_id: 1 },
        { username: "titan", password: "gym123", role: "gym_owner", gym_id: 2 },
        { username: "powerhouse", password: "gym123", role: "gym_owner", gym_id: 3 },
      ],
      gyms,
      members,
      payments: [],
      attendance: [],
      subscriptions: [],
      announcements: [
        { id: 1, title: "Welcome to GymSaaS", message: "Fee reminders are now available via WhatsApp. Happy training!", enabled: true },
      ],
      receiptSeq: 1000,
    };
  }

  let state = load();
  let session = JSON.parse(localStorage.getItem(SESSION_KEY) || "null");
  let superTab = "overview";
  let gymTab = "overview";
  let gymSearch = "";

  function load() {
    try {
      const raw = localStorage.getItem(STORE_KEY);
      if (raw) return JSON.parse(raw);
    } catch (e) { /* fall through to seed */ }
    const s = seedState();
    localStorage.setItem(STORE_KEY, JSON.stringify(s));
    return s;
  }
  function save() {
    localStorage.setItem(STORE_KEY, JSON.stringify(state));
  }
  function persistSession() {
    if (session) localStorage.setItem(SESSION_KEY, JSON.stringify(session));
    else localStorage.removeItem(SESSION_KEY);
  }

  // ---------- Domain logic ----------
  function gymState(g) {
    if (g.status === "Suspended" || g.status === "Expired") return g.status;
    const diff = daysBetween(g.expiry_date, todayISO());
    if (diff < 0) return "Expired";
    if (diff <= 7) return "Expiring Soon";
    return "Active";
  }
  function memberStatus(m) {
    const diff = daysBetween(m.due_date, todayISO());
    if (diff < 0) return "Overdue";
    if (diff <= 5) return "Due Soon";
    return "Paid";
  }
  function gymMembers(gymId) {
    return state.members.filter((m) => m.gym_id === gymId);
  }
  function monthPrefix() {
    return todayISO().slice(0, 7);
  }
  function monthlyCollected(gymId) {
    return state.payments
      .filter((p) => p.gym_id === gymId && p.paid_on.startsWith(monthPrefix()))
      .reduce((sum, p) => sum + p.amount, 0);
  }
  function todaysCheckins(gymId) {
    return state.attendance.filter((a) => a.gym_id === gymId && a.day === todayISO());
  }
  function activeAnnouncement() {
    return state.announcements.find((a) => a.enabled) || null;
  }
  function recordPayment(gymId, memberId) {
    const m = state.members.find((x) => x.id === memberId && x.gym_id === gymId);
    if (!m) return null;
    const alreadyToday = state.payments.some(
      (p) => p.member_id === memberId && p.paid_on === todayISO());
    if (alreadyToday) return { duplicate: true };
    const days = PLAN_DAYS[m.plan] || 30;
    const base = m.due_date > todayISO() ? m.due_date : todayISO();
    m.due_date = addDays(base, days);
    state.receiptSeq += 1;
    const receipt = {
      id: uid(), gym_id: gymId, member_id: memberId, amount: m.fee,
      paid_on: todayISO(), receipt_no: `RCT-${gymId}-${state.receiptSeq}`,
    };
    state.payments.unshift(receipt);
    save();
    return { receipt, member: m };
  }
  function checkIn(gymId, memberId) {
    const day = todayISO();
    if (state.attendance.some((a) => a.gym_id === gymId && a.member_id === memberId && a.day === day)) {
      return false;
    }
    state.attendance.unshift({
      id: uid(), gym_id: gymId, member_id: memberId, day,
      checked_at: new Date().toTimeString().slice(0, 5),
    });
    save();
    return true;
  }
  function receiptText(gym, m, amount, newDue) {
    return `*${gym.name} - Payment Receipt*\nMember: ${m.name}\nPlan: ${m.plan}\nAmount Paid: ${pkr(amount)}\nPaid On: ${todayISO()}\nNext Due Date: ${newDue}\nThank you for training with us!`;
  }
  function reminderText(gym, m) {
    return `Assalam o Alaikum ${m.name}, this is ${gym.name}. Your fee of ${pkr(m.fee)} is due on ${m.due_date}. Kindly pay at your earliest convenience. Shukriya!`;
  }

  // ---------- Views ----------
  function showView(name) {
    ["login", "locked", "super", "gym"].forEach((v) => {
      const el = $("#view-" + v);
      if (el) el.classList.toggle("hidden", v !== name);
    });
  }

  function toast(msg, kind = "ok") {
    const colors = { ok: "bg-emerald-600", err: "bg-red-600", warn: "bg-amber-500" };
    const el = document.createElement("div");
    el.className = `toast text-white ${colors[kind] || colors.ok}`;
    el.textContent = msg;
    $("#toasts").appendChild(el);
    setTimeout(() => {
      el.classList.add("out");
      setTimeout(() => el.remove(), 300);
    }, 2800);
  }

  function openModal(html, onMount) {
    $("#modal-box").innerHTML = html;
    const modal = $("#modal");
    modal.classList.remove("hidden");
    modal.classList.add("flex");
    if (onMount) onMount($("#modal-box"));
  }
  function closeModal() {
    const modal = $("#modal");
    modal.classList.add("hidden");
    modal.classList.remove("flex");
    $("#modal-box").innerHTML = "";
  }

  // ---------- Login ----------
  function login(username, password) {
    const u = state.users.find((x) => x.username === username.trim() && x.password === password);
    if (!u) {
      toast("Invalid username or password", "err");
      return;
    }
    if (u.role === "gym_owner") {
      const gym = state.gyms.find((g) => g.id === u.gym_id);
      const s = gymState(gym);
      if (s === "Suspended" || s === "Expired") {
        session = null;
        persistSession();
        showView("locked");
        return;
      }
    }
    session = { username: u.username, role: u.role, gym_id: u.gym_id, impersonated: false };
    persistSession();
    toast("Welcome back!");
    route();
  }

  function logout() {
    session = null;
    persistSession();
    showView("login");
  }

  // ---------- Super admin ----------
  function renderSuper() {
    const main = $("#super-main");
    $$("[data-tab]").forEach((b) => b.classList.toggle("active", b.dataset.tab === superTab));
    if (superTab === "overview") main.innerHTML = superOverview();
    if (superTab === "gyms") main.innerHTML = superGyms();
    if (superTab === "billing") main.innerHTML = superBilling();
    if (superTab === "announce") main.innerHTML = superAnnouncements();
  }

  function superOverview() {
    const active = state.gyms.filter((g) => ["Active", "Expiring Soon"].includes(gymState(g)));
    const inactive = state.gyms.length - active.length;
    const revenue = active.filter((g) => g.software_paid).reduce((s, g) => s + g.software_fee, 0);
    const totalMembers = state.members.length;
    return `
      <h2 class="text-2xl font-bold">Platform Overview</h2>
      <div class="grid grid-cols-2 lg:grid-cols-5 gap-4">
        ${kpi("Registered Gyms", state.gyms.length)}
        ${kpi("Active Gyms", active.length)}
        ${kpi("Suspended / Expired", inactive)}
        ${kpi("SaaS Revenue (PKR/mo)", revenue.toLocaleString())}
        ${kpi("Members Across Gyms", totalMembers)}
      </div>
      <div class="card p-5 hover-lift">
        <h3 class="font-semibold mb-3">Software Fee by Gym</h3>
        ${barChart(state.gyms.map((g) => ({ label: g.name, value: g.software_fee })))}
      </div>`;
  }

  function kpi(title, value) {
    return `<div class="card p-5 hover-lift">
      <div class="text-sm text-slate-400">${esc(title)}</div>
      <div class="text-3xl font-bold mt-2">${esc(value)}</div></div>`;
  }

  function barChart(items) {
    const max = Math.max(1, ...items.map((i) => i.value));
    return items.map((i) => `
      <div class="mb-3">
        <div class="flex justify-between text-sm mb-1"><span>${esc(i.label)}</span><span>${pkr(i.value)}</span></div>
        <div class="h-3 bg-slate-800 rounded"><div class="h-3 rounded bg-emerald-500" style="width:${(i.value / max) * 100}%"></div></div>
      </div>`).join("");
  }

  function stateBadge(s) {
    const map = { Active: "b-pos", Paid: "b-pos", "Expiring Soon": "b-warn", "Due Soon": "b-warn",
      Expired: "b-neg", Overdue: "b-neg", Suspended: "b-neg", Live: "b-pos", Disabled: "b-grey" };
    return `<span class="badge ${map[s] || "b-grey"}">${esc(s)}</span>`;
  }

  function superGyms() {
    return `
      <div class="flex items-center justify-between">
        <h2 class="text-2xl font-bold">Manage Gyms</h2>
        <button class="btn btn-primary" data-act="add-gym">+ Add New Gym</button>
      </div>
      ${state.gyms.map((g) => {
        const s = gymState(g);
        return `<div class="card p-4 hover-lift">
          <div class="flex items-center justify-between flex-wrap gap-2">
            <div>
              <div class="font-semibold text-lg">${esc(g.name)}</div>
              <div class="text-xs text-slate-400">${esc(g.owner_name)} · ${esc(g.city)} · ${esc(g.plan)} · Limit ${g.max_members} · Expires ${g.expiry_date}</div>
            </div>
            ${stateBadge(s)}
          </div>
          <div class="flex gap-2 flex-wrap mt-3">
            <button class="btn btn-sm btn-good" data-act="activate" data-id="${g.id}">Activate</button>
            <button class="btn btn-sm btn-bad" data-act="suspend" data-id="${g.id}">Suspend (Lock)</button>
            <button class="btn btn-sm btn-soft" data-act="extend" data-id="${g.id}">+30 Days</button>
            <button class="btn btn-sm btn-soft" data-act="edit-gym" data-id="${g.id}">Edit</button>
            <button class="btn btn-sm btn-soft" data-act="login-as" data-id="${g.id}">Login as Gym</button>
            <button class="btn btn-sm btn-soft" data-act="reset-pw" data-id="${g.id}">Reset Password</button>
            <button class="btn btn-sm btn-bad" data-act="delete-gym" data-id="${g.id}">Delete</button>
          </div></div>`;
      }).join("")}`;
  }

  function gymForm(g) {
    const isNew = !g;
    const v = (k, d) => (isNew ? d : g[k]);
    return `
      <h3 class="text-xl font-bold mb-4">${isNew ? "Add New Gym" : "Edit Gym"}</h3>
      <div class="grid grid-cols-2 gap-3">
        <div class="col-span-2"><label class="text-sm">Gym Name</label><input id="f-name" class="field" value="${esc(v("name", ""))}" /></div>
        <div><label class="text-sm">Owner Name</label><input id="f-owner" class="field" value="${esc(v("owner_name", ""))}" /></div>
        <div><label class="text-sm">City</label><input id="f-city" class="field" value="${esc(v("city", ""))}" /></div>
        <div><label class="text-sm">Phone (e.g. 923001112233)</label><input id="f-phone" class="field" value="${esc(v("phone", ""))}" /></div>
        <div><label class="text-sm">Plan</label>
          <select id="f-plan" class="field">${["Basic", "Pro", "Enterprise"].map((p) =>
            `<option ${v("plan", "Basic") === p ? "selected" : ""}>${p}</option>`).join("")}</select></div>
        <div><label class="text-sm">Software Fee (PKR)</label><input id="f-fee" type="number" class="field" value="${v("software_fee", 2500)}" /></div>
        <div><label class="text-sm">Member Limit</label><input id="f-max" type="number" class="field" value="${v("max_members", 60)}" /></div>
        <div><label class="text-sm">Expiry (YYYY-MM-DD)</label><input id="f-exp" class="field" value="${v("expiry_date", addDays(todayISO(), 30))}" /></div>
        ${isNew ? `
        <div><label class="text-sm">Login Username</label><input id="f-user" class="field" /></div>
        <div><label class="text-sm">Login Password</label><input id="f-pass" type="password" class="field" /></div>` : ""}
      </div>
      <div class="flex justify-end gap-2 mt-5">
        <button class="btn btn-soft" data-act="modal-cancel">Cancel</button>
        <button class="btn btn-primary" data-act="save-gym" data-id="${g ? g.id : ""}">Save</button>
      </div>`;
  }

  function superBilling() {
    return `
      <h2 class="text-2xl font-bold">SaaS Billing & Subscription Tracker</h2>
      <div class="card p-4 overflow-x-auto">
        <table class="grid-table">
          <thead><tr><th>Gym</th><th>Owner</th><th>Monthly Fee</th><th>Status</th><th>Expiry</th><th></th></tr></thead>
          <tbody>${state.gyms.map((g) => `
            <tr>
              <td>${esc(g.name)}</td><td>${esc(g.owner_name)}</td><td>${pkr(g.software_fee)}</td>
              <td>${g.software_paid ? stateBadge("Paid") : stateBadge("Overdue")}</td>
              <td>${g.expiry_date}</td>
              <td class="flex gap-2 justify-end">
                <button class="btn btn-sm btn-soft" data-act="toggle-paid" data-id="${g.id}">Mark ${g.software_paid ? "Unpaid" : "Paid"}</button>
                <button class="btn btn-sm btn-good" data-act="wa-billing" data-id="${g.id}">WhatsApp Reminder</button>
              </td>
            </tr>`).join("")}</tbody>
        </table>
      </div>`;
  }

  function superAnnouncements() {
    const cur = activeAnnouncement();
    return `
      <h2 class="text-2xl font-bold">Global Announcements</h2>
      <div class="card p-5 hover-lift">
        <p class="text-sm text-slate-400 mb-2">Shown on all gym dashboards</p>
        <textarea id="ann-msg" class="field" rows="3">${esc(cur ? cur.message : "")}</textarea>
        <div class="flex justify-end mt-3"><button class="btn btn-primary" data-act="publish">Publish Banner</button></div>
      </div>
      <h3 class="font-semibold mt-2">History</h3>
      ${state.announcements.map((a) => `
        <div class="card p-4 flex items-center justify-between gap-3">
          <span class="flex-1">${esc(a.message)}</span>
          ${stateBadge(a.enabled ? "Live" : "Disabled")}
          <button class="btn btn-sm btn-soft" data-act="toggle-ann" data-id="${a.id}">Toggle</button>
        </div>`).join("")}`;
  }

  // ---------- Gym owner ----------
  function renderGym() {
    const gym = state.gyms.find((g) => g.id === session.gym_id);
    $("#gym-title").textContent = `${gym.name} · Dashboard`;
    $("#exit-support").classList.toggle("hidden", !session.impersonated);
    const ann = activeAnnouncement();
    $("#gym-banner").innerHTML = ann
      ? `<div class="card p-4 border-l-4 border-violet-500 fade-slide">📢 ${esc(ann.message)}</div>` : "";
    const s = gymState(gym);
    $("#gym-badge").innerHTML = `<div class="flex items-center gap-3"><span class="text-slate-400">Software subscription:</span>
      ${stateBadge(s)} <span class="text-sm text-slate-400">expires ${gym.expiry_date}</span></div>`;

    const members = gymMembers(gym.id);
    const pending = members.filter((m) => memberStatus(m) === "Overdue").reduce((s2, m) => s2 + m.fee, 0);
    $("#gym-kpis").innerHTML = [
      kpi("Active Members", members.length),
      kpi("Collected (This Month)", pkr(monthlyCollected(gym.id))),
      kpi("Pending / Overdue", pkr(pending)),
      kpi("Today's Check-ins", todaysCheckins(gym.id).length),
    ].join("");

    $$("[data-gtab]").forEach((b) => b.classList.toggle("active", b.dataset.gtab === gymTab));
    const panel = $("#gym-panel");
    if (gymTab === "overview") panel.innerHTML = gymOverview(gym);
    if (gymTab === "members") panel.innerHTML = gymMembersPanel(gym);
    if (gymTab === "payments") panel.innerHTML = gymPayments(gym);
    if (gymTab === "checkin") panel.innerHTML = gymCheckin(gym);
  }

  function gymOverview(gym) {
    const members = gymMembers(gym.id);
    const collected = monthlyCollected(gym.id);
    const pending = members.filter((m) => memberStatus(m) === "Overdue").reduce((s, m) => s + m.fee, 0);
    const flagged = members.filter((m) => ["Overdue", "Due Soon"].includes(memberStatus(m)))
      .sort((a, b) => a.due_date.localeCompare(b.due_date));
    const total = collected + pending || 1;
    return `
      <div class="card p-5 hover-lift">
        <h3 class="font-semibold mb-3">Collected vs Pending Dues</h3>
        ${barChart([{ label: "Collected", value: collected }, { label: "Pending", value: pending }])}
        <p class="text-xs text-slate-500 mt-2">Collected share: ${Math.round((collected / total) * 100)}%</p>
      </div>
      <div class="card p-5">
        <h3 class="font-semibold mb-3">Expiring Soon / Overdue Members</h3>
        ${flagged.length ? flagged.map((m) => `
          <div class="flex items-center justify-between gap-3 py-2 border-b border-slate-800">
            <div><div class="font-medium">${esc(m.name)}</div><div class="text-xs text-slate-400">Due ${m.due_date}</div></div>
            ${stateBadge(memberStatus(m))}
            <a class="btn btn-sm btn-good" target="_blank" rel="noopener"
               href="${waLink(m.phone, reminderText(gym, m))}">Send Reminder</a>
          </div>`).join("") : `<p class="text-slate-400">Everyone is up to date. Great work!</p>`}
      </div>`;
  }

  function gymMembersPanel(gym) {
    const count = gymMembers(gym.id).length;
    const list = gymMembers(gym.id).filter((m) =>
      !gymSearch || (m.name + m.phone).toLowerCase().includes(gymSearch.toLowerCase()));
    return `
      <div class="flex flex-wrap gap-2 items-center justify-between">
        <input id="member-search" class="field max-w-xs" placeholder="Search by name or phone" value="${esc(gymSearch)}" />
        <div class="flex items-center gap-3">
          <span class="text-sm text-slate-400">Members: ${count} / ${gym.max_members}</span>
          <button class="btn btn-primary" data-act="add-member">+ Add Member</button>
        </div>
      </div>
      ${list.length ? list.map((m) => {
        const s = memberStatus(m);
        return `<div class="card p-4 hover-lift">
          <div class="flex items-center justify-between flex-wrap gap-2">
            <div>
              <div class="font-semibold">${esc(m.name)}</div>
              <div class="text-xs text-slate-400">${esc(m.phone)} · ${m.plan} · ${pkr(m.fee)} · Join ${m.join_date} · Due ${m.due_date}</div>
            </div>
            ${stateBadge(s)}
          </div>
          <div class="flex flex-wrap gap-2 mt-3">
            <button class="btn btn-sm btn-good" data-act="mark-paid" data-id="${m.id}">Mark as Paid</button>
            <button class="btn btn-sm btn-soft" data-act="checkin-member" data-id="${m.id}">Check In</button>
            <a class="btn btn-sm btn-soft" target="_blank" rel="noopener"
               href="${waLink(m.phone, reminderText(gym, m))}">Fee Reminder</a>
            <button class="btn btn-sm btn-soft" data-act="edit-member" data-id="${m.id}">Edit</button>
            <button class="btn btn-sm btn-bad" data-act="delete-member" data-id="${m.id}">Delete</button>
          </div></div>`;
      }).join("") : `<p class="text-slate-400">No members found.</p>`}`;
  }

  function memberForm(m, gym) {
    const isNew = !m;
    const v = (k, d) => (isNew ? d : m[k]);
    return `
      <h3 class="text-xl font-bold mb-4">${isNew ? "Add Member" : "Edit Member"}</h3>
      <div class="grid grid-cols-2 gap-3">
        <div class="col-span-2"><label class="text-sm">Full Name</label><input id="m-name" class="field" value="${esc(v("name", ""))}" /></div>
        <div class="col-span-2"><label class="text-sm">Phone / WhatsApp</label><input id="m-phone" class="field" value="${esc(v("phone", ""))}" /></div>
        <div><label class="text-sm">Plan</label>
          <select id="m-plan" class="field">${["Monthly", "Quarterly", "Annual"].map((p) =>
            `<option ${v("plan", "Monthly") === p ? "selected" : ""}>${p}</option>`).join("")}</select></div>
        <div><label class="text-sm">Fee (PKR)</label><input id="m-fee" type="number" class="field" value="${v("fee", 3000)}" /></div>
        <div><label class="text-sm">Join Date</label><input id="m-join" class="field" value="${v("join_date", todayISO())}" /></div>
        <div><label class="text-sm">Due Date</label><input id="m-due" class="field" value="${v("due_date", addDays(todayISO(), 30))}" /></div>
      </div>
      <div class="flex justify-end gap-2 mt-5">
        <button class="btn btn-soft" data-act="modal-cancel">Cancel</button>
        <button class="btn btn-primary" data-act="save-member" data-id="${isNew ? "" : m.id}">Save</button>
      </div>`;
  }

  function gymPayments(gym) {
    const rows = state.payments.filter((p) => p.gym_id === gym.id);
    return `
      <div class="card p-4 overflow-x-auto">
        <h3 class="font-semibold mb-3">Payment History</h3>
        <table class="grid-table">
          <thead><tr><th>Member</th><th>Amount</th><th>Paid On</th><th>Receipt</th></tr></thead>
          <tbody>${rows.length ? rows.map((p) => {
            const m = state.members.find((x) => x.id === p.member_id);
            return `<tr><td>${esc(m ? m.name : "")}</td><td>${pkr(p.amount)}</td><td>${p.paid_on}</td><td>${esc(p.receipt_no)}</td></tr>`;
          }).join("") : `<tr><td colspan="4" class="text-slate-400">No payments yet.</td></tr>`}</tbody>
        </table>
      </div>`;
  }

  function gymCheckin(gym) {
    const members = gymMembers(gym.id);
    const logs = todaysCheckins(gym.id);
    return `
      <div class="card p-5">
        <h3 class="font-semibold mb-3">Quick Attendance Check-In</h3>
        <div class="flex gap-2 flex-wrap">
          <select id="checkin-select" class="field max-w-md">${members.map((m) =>
            `<option value="${m.id}">${esc(m.name)} (${esc(m.phone)})</option>`).join("")}</select>
          <button class="btn btn-primary" data-act="do-checkin">Check In</button>
        </div>
      </div>
      <div class="card p-5">
        <h3 class="font-semibold mb-2">Today's Check-in Log</h3>
        ${logs.length ? logs.map((a) => {
          const m = state.members.find((x) => x.id === a.member_id);
          return `<div class="text-sm py-1 border-b border-slate-800">${esc(a.checked_at)} · ${esc(m ? m.name : "")}</div>`;
        }).join("") : `<p class="text-slate-400">No check-ins yet today.</p>`}
      </div>`;
  }

  // ---------- Routing ----------
  function route() {
    if (!session) return showView("login");
    if (session.role === "super_admin") {
      showView("super");
      renderSuper();
    } else {
      const gym = state.gyms.find((g) => g.id === session.gym_id);
      const s = gymState(gym);
      if (s === "Suspended" || s === "Expired") return showView("locked");
      showView("gym");
      renderGym();
    }
  }

  // ---------- Event wiring ----------
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-act],[data-tab],[data-gtab],[data-goto],[data-logout],.btn-theme,#btn-theme-login,#btn-signin,#demo-super,#demo-gym,#exit-support");
    if (!t) return;

    if (t.id === "btn-signin") {
      return login($("#login-username").value, $("#login-password").value);
    }
    if (t.id === "demo-super") return login("admin", "admin123");
    if (t.id === "demo-gym") return login("iron", "gym123");
    if (t.dataset.goto === "login") return showView("login");
    if (t.hasAttribute("data-logout")) return logout();
    if (t.classList.contains("btn-theme") || t.id === "btn-theme-login") {
      document.documentElement.classList.toggle("dark");
      return;
    }
    if (t.id === "exit-support") {
      session = { username: "admin", role: "super_admin", gym_id: null, impersonated: false };
      persistSession();
      return route();
    }
    if (t.dataset.tab) {
      superTab = t.dataset.tab;
      return renderSuper();
    }
    if (t.dataset.gtab) {
      gymTab = t.dataset.gtab;
      return renderGym();
    }

    const act = t.dataset.act;
    const id = Number(t.dataset.id);
    const gymId = session && session.gym_id;

    switch (act) {
      case "modal-cancel": return closeModal();
      case "add-gym": return openModal(gymForm(null));
      case "edit-gym": return openModal(gymForm(state.gyms.find((g) => g.id === id)));
      case "save-gym": return saveGym(id);
      case "activate": return setGym(id, "Active");
      case "suspend": return setGym(id, "Suspended");
      case "extend": {
        const g = state.gyms.find((x) => x.id === id);
        g.expiry_date = addDays(g.expiry_date > todayISO() ? g.expiry_date : todayISO(), 30);
        g.status = "Active";
        save(); toast(`Extended to ${g.expiry_date}`); return route();
      }
      case "delete-gym": {
        if (!confirm("Delete this gym and all its data?")) return;
        state.gyms = state.gyms.filter((g) => g.id !== id);
        state.members = state.members.filter((m) => m.gym_id !== id);
        state.payments = state.payments.filter((p) => p.gym_id !== id);
        state.attendance = state.attendance.filter((a) => a.gym_id !== id);
        state.users = state.users.filter((u) => u.gym_id !== id);
        save(); toast("Gym deleted", "warn"); return route();
      }
      case "reset-pw": {
        const g = state.gyms.find((x) => x.id === id);
        openModal(`<h3 class="text-lg font-bold mb-3">Reset password · ${esc(g.name)}</h3>
          <input id="pw-new" type="password" class="field" placeholder="New password" />
          <div class="flex justify-end gap-2 mt-4"><button class="btn btn-soft" data-act="modal-cancel">Cancel</button>
          <button class="btn btn-primary" data-act="save-pw" data-id="${id}">Update</button></div>`);
        return;
      }
      case "save-pw": {
        const pw = $("#pw-new").value;
        if (!pw) return toast("Enter a password", "err");
        const u = state.users.find((x) => x.gym_id === id);
        if (u) u.password = pw;
        save(); closeModal(); return toast("Password updated");
      }
      case "login-as": {
        const owner = state.users.find((u) => u.gym_id === id);
        session = { username: owner.username, role: "gym_owner", gym_id: id, impersonated: true };
        persistSession(); toast("Now viewing gym as support"); return route();
      }
      case "toggle-paid": {
        const g = state.gyms.find((x) => x.id === id);
        g.software_paid = !g.software_paid; save(); return renderSuper();
      }
      case "wa-billing": {
        const g = state.gyms.find((x) => x.id === id);
        const msg = `Assalam o Alaikum ${g.owner_name}, your GymSaaS subscription fee of ${pkr(g.software_fee)} is due. Kindly pay to avoid service interruption. Thank you!`;
        return window.open(waLink(g.phone, msg), "_blank", "noopener");
      }
      case "publish": {
        const msg = $("#ann-msg").value.trim();
        if (!msg) return toast("Message cannot be empty", "err");
        state.announcements.forEach((a) => (a.enabled = false));
        state.announcements.unshift({ id: uid(), title: "Announcement", message: msg, enabled: true });
        save(); toast("Announcement published"); return renderSuper();
      }
      case "toggle-ann": {
        const a = state.announcements.find((x) => x.id === id);
        a.enabled = !a.enabled; save(); return renderSuper();
      }
      case "add-member": return openModal(memberForm(null, gymId ? state.gyms.find((g) => g.id === gymId) : null));
      case "edit-member": return openModal(memberForm(state.members.find((m) => m.id === id)));
      case "save-member": return saveMember(id);
      case "delete-member": {
        if (!confirm("Delete this member?")) return;
        state.members = state.members.filter((m) => m.id !== id);
        save(); toast("Member deleted", "warn"); return renderGym();
      }
      case "mark-paid": return markPaid(id);
      case "checkin-member": {
        const ok = checkIn(gymId, id);
        toast(ok ? "Checked in" : "Already checked in today", ok ? "ok" : "warn");
        return renderGym();
      }
      case "do-checkin": {
        const memberId = Number($("#checkin-select").value);
        const ok = checkIn(gymId, memberId);
        toast(ok ? "Checked in!" : "Already checked in today", ok ? "ok" : "warn");
        return renderGym();
      }
    }
  });

  document.addEventListener("input", (e) => {
    if (e.target.id === "member-search") {
      gymSearch = e.target.value;
      const gym = state.gyms.find((g) => g.id === session.gym_id);
      const panel = $("#gym-panel");
      const pos = e.target.selectionStart;
      panel.innerHTML = gymMembersPanel(gym);
      const el = $("#member-search");
      if (el) { el.focus(); el.setSelectionRange(pos, pos); }
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.target.id === "login-password") {
      login($("#login-username").value, $("#login-password").value);
    }
    if (e.key === "Escape") closeModal();
  });

  // ---------- Mutations ----------
  function setGym(id, status) {
    const g = state.gyms.find((x) => x.id === id);
    g.status = status; save();
    toast(`${g.name} set to ${status}`, status === "Suspended" ? "warn" : "ok");
    route();
  }

  function saveGym(id) {
    const val = (sel) => $(sel).value.trim();
    const name = val("#f-name"), owner = val("#f-owner");
    const exp = val("#f-exp");
    if (!name || !owner) return toast("Gym name and owner are required", "err");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(exp)) return toast("Expiry must be YYYY-MM-DD", "err");
    const data = {
      name, owner_name: owner, city: val("#f-city"), phone: val("#f-phone"),
      plan: $("#f-plan").value, software_fee: Number($("#f-fee").value || 0),
      max_members: Number($("#f-max").value || 0), expiry_date: exp,
    };
    if (id) {
      Object.assign(state.gyms.find((g) => g.id === id), data);
      toast("Gym updated");
    } else {
      const user = val("#f-user"), pass = val("#f-pass");
      if (!user || !pass) return toast("Username and password are required", "err");
      if (state.users.some((u) => u.username === user)) return toast("Username already exists", "err");
      const newId = Math.max(0, ...state.gyms.map((g) => g.id)) + 1;
      state.gyms.push({ id: newId, status: "Active", software_paid: true, username: user, ...data });
      state.users.push({ username: user, password: pass, role: "gym_owner", gym_id: newId });
      toast("Gym created");
    }
    save(); closeModal(); route();
  }

  function saveMember(id) {
    const val = (sel) => $(sel).value.trim();
    const name = val("#m-name"), phone = val("#m-phone");
    const join = val("#m-join"), due = val("#m-due");
    if (!name || !phone) return toast("Name and phone are required", "err");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(join) || !/^\d{4}-\d{2}-\d{2}$/.test(due)) {
      return toast("Dates must be YYYY-MM-DD", "err");
    }
    const data = { name, phone, plan: $("#m-plan").value, fee: Number($("#m-fee").value || 0),
      join_date: join, due_date: due };
    if (id) {
      Object.assign(state.members.find((m) => m.id === id), data);
      toast("Member updated");
    } else {
      const gym = state.gyms.find((g) => g.id === session.gym_id);
      if (gymMembers(gym.id).length >= gym.max_members) {
        return toast("Member limit reached. Contact support to upgrade.", "err");
      }
      state.members.push({ id: uid(), gym_id: gym.id, ...data });
      toast("Member added");
    }
    save(); closeModal(); renderGym();
  }

  function markPaid(memberId) {
    const gym = state.gyms.find((g) => g.id === session.gym_id);
    const res = recordPayment(gym.id, memberId);
    if (!res) return;
    if (res.duplicate) return toast("Payment already recorded today", "warn");
    const r = receiptText(gym, res.member, res.receipt.amount, res.member.due_date);
    toast(`Payment logged. Next due ${res.member.due_date}`);
    openModal(`<h3 class="text-xl font-bold mb-3">Digital Receipt</h3>
      <pre class="whitespace-pre-wrap text-sm bg-slate-900 p-3 rounded">${esc(r)}</pre>
      <div class="flex justify-end gap-2 mt-4">
        <button class="btn btn-soft" data-act="modal-cancel">Close</button>
        <a class="btn btn-good" target="_blank" rel="noopener" href="${waLink(res.member.phone, r)}">Send Receipt</a>
      </div>`);
    renderGym();
  }

  // ---------- Boot ----------
  document.addEventListener("DOMContentLoaded", () => {
    route();
  });
  if (document.readyState !== "loading") route();
})();