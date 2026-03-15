"""
CrewAI Customer Support System - Frontend
Streamlit UI: Login, Dashboard, Chat (multi-agent), Agents, Analytics, Governance
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime

API_BASE_URL = "http://localhost:8000"

st.set_page_config(
    page_title="CrewAI Support System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Session state defaults ─────────────────────────────────────────────────────

for key, default in {
    "user_id": None,
    "username": None,
    "current_ticket_id": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ── Helpers ────────────────────────────────────────────────────────────────────

def api(method: str, endpoint: str, data: dict = None, params: dict = None):
    url = f"{API_BASE_URL}{endpoint}"
    try:
        if method == "GET":
            r = requests.get(url, params=params, timeout=90)
        elif method == "POST":
            r = requests.post(url, json=data, params=params, timeout=90)
        elif method == "PUT":
            r = requests.put(url, json=data, params=params, timeout=90)
        else:
            return None
        if r.status_code in (200, 201):
            return r.json() if r.content else {}
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text or f"HTTP {r.status_code}"
        st.error(f"API Error {r.status_code}: {detail}")
        return None
    except requests.exceptions.ConnectionError:
        st.error("Cannot reach backend. Is it running on port 8000?")
        return None
    except Exception as e:
        st.error(f"Request error: {e}")
        return None


def backend_healthy():
    try:
        return requests.get(f"{API_BASE_URL}/health", timeout=2).status_code == 200
    except Exception:
        return False


STATUS_COLORS = {
    "open": "🔵",
    "in_progress": "🟡",
    "resolved": "🟢",
    "closed": "⚫",
}

PRIORITY_COLORS = {
    "low": "🟢",
    "medium": "🟡",
    "high": "🟠",
    "critical": "🔴",
}

AGENT_ICONS = {
    "technical": "🔧",
    "billing": "💳",
    "hr": "👥",
    "sales": "🛒",
    "security": "🔒",
    "general": "💬",
    "triage": "🔀",
    "system": "⚙️",
}


def status_badge(s: str) -> str:
    return f"{STATUS_COLORS.get(s, '⚪')} {s.replace('_', ' ').title()}"


def priority_badge(p: str) -> str:
    return f"{PRIORITY_COLORS.get(p, '⚪')} {p.title()}"


def agent_icon(a: str) -> str:
    return AGENT_ICONS.get(a, "🤖")


def fmt_dt(dt_str) -> str:
    if not dt_str:
        return "—"
    try:
        dt = datetime.fromisoformat(str(dt_str).replace("Z", ""))
        return dt.strftime("%d %b %Y, %H:%M")
    except Exception:
        return str(dt_str)


# ── AUTH PAGES ─────────────────────────────────────────────────────────────────

def page_login():
    st.title("🤖 CrewAI Customer Support")

    _, col, _ = st.columns([1, 2, 1])
    with col:
        tab_login, tab_register = st.tabs(["Login", "Register"])

        with tab_login:
            st.subheader("Sign In")
            with st.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Login", use_container_width=True, type="primary")
            if submitted:
                if email and password:
                    result = api("POST", "/api/login", {"email": email, "password": password})
                    if result:
                        st.session_state.user_id = result["id"]
                        st.session_state.username = result["username"]
                        st.rerun()
                else:
                    st.warning("Please enter email and password.")

        with tab_register:
            st.subheader("Create Account")
            with st.form("register_form"):
                reg_username = st.text_input("Username")
                reg_email = st.text_input("Email")
                reg_password = st.text_input("Password", type="password")
                reg_fullname = st.text_input("Full Name")
                submitted = st.form_submit_button("Register", use_container_width=True, type="primary")
            if submitted:
                if all([reg_username, reg_email, reg_password, reg_fullname]):
                    result = api("POST", "/api/users", {
                        "username": reg_username,
                        "email": reg_email,
                        "password": reg_password,
                        "full_name": reg_fullname,
                    })
                    if result:
                        st.success("Account created! Please login.")
                else:
                    st.warning("Please fill in all fields.")


# ── DASHBOARD ──────────────────────────────────────────────────────────────────

def page_dashboard():
    st.title("📊 Dashboard")

    data = api("GET", "/api/analytics/dashboard")
    if data:
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Total Tickets", data["total_tickets"])
        c2.metric("🔵 Open", data["open_tickets"])
        c3.metric("🟡 In Progress", data["in_progress_tickets"])
        c4.metric("🟢 Resolved", data["resolved_tickets"])
        c5.metric("⚫ Closed", data["closed_tickets"])
        c6.metric("👤 Users", data["total_users"])

        st.caption(f"Avg resolution time: **{data['avg_resolution_hours']} hours**")

    st.markdown("---")

    # Ticket status donut chart
    if data and data["total_tickets"] > 0:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Ticket Status Breakdown")
            df_status = pd.DataFrame([
                {"Status": "Open", "Count": data["open_tickets"]},
                {"Status": "In Progress", "Count": data["in_progress_tickets"]},
                {"Status": "Resolved", "Count": data["resolved_tickets"]},
                {"Status": "Closed", "Count": data["closed_tickets"]},
            ])
            fig = px.pie(df_status, names="Status", values="Count", hole=0.4,
                         color_discrete_sequence=["#4A90E2", "#F5A623", "#7ED321", "#9B9B9B"])
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("Agent Activity")
            metrics = api("GET", "/api/analytics/agents")
            if metrics:
                df_m = pd.DataFrame(metrics)
                if not df_m.empty:
                    fig2 = px.bar(df_m, x="agent_name", y="total_interactions",
                                  color="resolved_tickets",
                                  labels={"agent_name": "Agent", "total_interactions": "Interactions"},
                                  title="Interactions vs Resolved")
                    st.plotly_chart(fig2, use_container_width=True)


# ── AGENTS PAGE ────────────────────────────────────────────────────────────────

def page_agents():
    st.title("🤖 Available Support Agents")
    st.markdown(
        "This system uses a **multi-agent pipeline** for every message:\n\n"
        "```\nUser Message → [1] Triage Agent → [2] Specialist Agent → [3] Resolution Checker\n```\n\n"
        "The **Triage Agent** (internal) classifies the issue and routes it to the best specialist. "
        "The **Specialist Agent** generates the response. The **Resolution Checker** "
        "detects if the issue was resolved and updates the ticket status automatically."
    )
    st.markdown("---")

    agents = api("GET", "/api/agents")
    if not agents:
        return

    for i in range(0, len(agents), 2):
        cols = st.columns(2)
        for j, agent in enumerate(agents[i: i + 2]):
            with cols[j]:
                icon = agent_icon(agent["agent_type"])
                with st.container(border=True):
                    st.subheader(f"{icon} {agent['name']}")
                    st.write(agent["description"])
                    st.markdown("**Capabilities:**")
                    for cap in agent["capabilities"]:
                        st.markdown(f"- {cap}")
                    if agent["keywords"]:
                        st.markdown(
                            "**Triggered by:** " +
                            " · ".join(f"`{k}`" for k in agent["keywords"][:6])
                        )
                    st.caption(f"Model: {agent['model']}")

    st.markdown("---")
    st.subheader("Ticket Lifecycle")
    st.markdown("""
| Status | Meaning |
|---|---|
| 🔵 **Open** | Ticket created, awaiting first response |
| 🟡 **In Progress** | Agent is actively working on the issue |
| 🟢 **Resolved** | Agent provided a resolution (auto-detected) |
| ⚫ **Closed** | User confirmed resolution and closed the ticket |

**Transitions:**
- `Open` → `In Progress`: first message sent
- `In Progress` → `Resolved`: agent response detected as conclusive
- `Resolved` → `Closed`: user clicks "Close Ticket"
- `Resolved/Closed` → `In Progress`: user clicks "Reopen Ticket"
""")


# ── CHAT PAGE ──────────────────────────────────────────────────────────────────

def render_message_history(ticket_id: int):
    messages = api("GET", f"/api/tickets/{ticket_id}/messages")
    if not messages:
        return
    for msg in messages:
        stype = msg.get("sender_type", "user")
        step = msg.get("step", "")
        agent_t = msg.get("agent_type", "")
        content = msg.get("content", "")

        if stype == "system":
            st.info(f"⚙️ {content}", icon=None)

        elif stype == "user":
            with st.chat_message("user"):
                st.markdown(content)
                st.caption(fmt_dt(msg["created_at"]))

        elif step == "triage":
            with st.expander(f"🔀 Triage — {fmt_dt(msg['created_at'])}", expanded=False):
                st.markdown(content)

        elif step == "specialist":
            icon = agent_icon(agent_t)
            with st.chat_message("assistant", avatar=icon):
                st.markdown(f"**{msg['sender']}**")
                st.markdown(content)
                st.caption(fmt_dt(msg["created_at"]))


EVENT_ICONS = {
    "created":      ("🎫", "Ticket Created"),
    "assigned":     ("🔀", "Agent Assigned"),
    "in_progress":  ("⚙️",  "Work Started"),
    "agent_working":("🤖", "Agent Working"),
    "resolved":     ("✅", "Resolved"),
    "closed":       ("⚫", "Closed"),
    "reopened":     ("🔄", "Reopened"),
    "message":      ("💬", "New Message"),
}


def render_ticket_timeline(ticket_id: int):
    events = api("GET", f"/api/tickets/{ticket_id}/timeline")
    if not events:
        st.info("No timeline events yet.")
        return

    for evt in events:
        etype = evt.get("event_type", "message")
        icon, label = EVENT_ICONS.get(etype, ("📌", etype.replace("_", " ").title()))
        actor = evt.get("actor", "system")
        desc = evt.get("description", "")
        ts = fmt_dt(evt.get("timestamp"))

        col1, col2 = st.columns([1, 8])
        with col1:
            st.markdown(f"## {icon}")
        with col2:
            st.markdown(f"**{label}** — *{actor}*")
            st.markdown(desc)
            st.caption(ts)
        st.markdown("---")


def page_chat():
    st.title("💬 Support Chat")

    # ── Sidebar: ticket list ───────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("---")
        st.subheader("My Tickets")

        if st.button("➕ New Ticket", use_container_width=True, type="primary"):
            st.session_state.show_new_ticket = True
            st.session_state.current_ticket_id = None

        tickets = api("GET", "/api/tickets", params={"user_id": st.session_state.user_id, "limit": 50})

        if tickets:
            for t in tickets:
                label = f"{STATUS_COLORS.get(t['status'], '⚪')} #{t['id']} {t['title'][:28]}"
                if st.button(label, use_container_width=True, key=f"ticket_{t['id']}"):
                    st.session_state.current_ticket_id = t["id"]
                    st.session_state.show_new_ticket = False
                    st.rerun()
        else:
            st.caption("No tickets yet.")

    # ── New ticket form ────────────────────────────────────────────────────────
    if st.session_state.get("show_new_ticket"):
        st.subheader("Create New Ticket")
        with st.form("new_ticket_form"):
            title = st.text_input("Title", placeholder="Brief description of your issue")
            description = st.text_area("Description", placeholder="Explain your issue in detail...", height=100)
            priority = st.selectbox("Priority", ["low", "medium", "high", "critical"])
            submitted = st.form_submit_button("Create Ticket", type="primary")

        if submitted:
            if title and description:
                result = api("POST", "/api/tickets", {
                    "title": title,
                    "description": description,
                    "priority": priority,
                }, params={"user_id": st.session_state.user_id})
                if result:
                    st.session_state.current_ticket_id = result["id"]
                    st.session_state.show_new_ticket = False
                    st.success(f"Ticket #{result['id']} created — assigned to **{result['assigned_agent']}** agent.")
                    st.rerun()
            else:
                st.warning("Please fill in title and description.")
        return

    # ── Ticket view ────────────────────────────────────────────────────────────
    if not st.session_state.current_ticket_id:
        st.info("Select a ticket from the sidebar or create a new one.")
        return

    ticket = api("GET", f"/api/tickets/{st.session_state.current_ticket_id}")
    if not ticket:
        return

    # Ticket header
    col1, col2, col3, col4 = st.columns([3, 2, 2, 3])
    col1.markdown(f"### {ticket['title']}")
    col2.markdown(f"**Status:** {status_badge(ticket['status'])}")
    col3.markdown(f"**Priority:** {priority_badge(ticket['priority'])}")
    col4.markdown(f"**Agent:** {agent_icon(ticket['assigned_agent'])} {ticket['assigned_agent'].title()}")

    # Action buttons
    btn1, btn2, btn3, _ = st.columns([2, 2, 2, 4])
    with btn1:
        if ticket["status"] in ("resolved", "in_progress", "open"):
            if st.button("✅ Close Ticket", use_container_width=True):
                result = api("POST", f"/api/tickets/{ticket['id']}/close",
                             params={"user_id": st.session_state.user_id})
                if result:
                    st.success("Ticket closed.")
                    st.rerun()
    with btn2:
        if ticket["status"] in ("resolved", "closed"):
            if st.button("🔄 Reopen", use_container_width=True):
                result = api("POST", f"/api/tickets/{ticket['id']}/reopen",
                             params={"user_id": st.session_state.user_id})
                if result:
                    st.info("Ticket reopened.")
                    st.rerun()
    with btn3:
        if ticket.get("resolved_at"):
            st.caption(f"Resolved: {fmt_dt(ticket['resolved_at'])}")
        elif ticket.get("created_at"):
            st.caption(f"Opened: {fmt_dt(ticket['created_at'])}")

    if ticket["resolution_summary"]:
        with st.expander("📋 Resolution Summary", expanded=False):
            st.markdown(ticket["resolution_summary"])

    st.markdown("---")

    chat_tab, timeline_tab = st.tabs(["💬 Chat", "🕐 Timeline"])

    # ── CHAT TAB ──────────────────────────────────────────────────────────────
    with chat_tab:
        render_message_history(ticket["id"])

        if ticket["status"] == "closed":
            st.warning("This ticket is closed. Reopen it to send more messages.")
        else:
            st.markdown("---")
            with st.form("chat_form", clear_on_submit=True):
                user_msg = st.text_area(
                    "Your message",
                    placeholder="Describe your issue or ask a follow-up question...",
                    height=80,
                )
                send = st.form_submit_button("Send Message ➤", type="primary", use_container_width=True)

            if send:
                if not user_msg.strip():
                    st.warning("Please type a message.")
                else:
                    with st.spinner("Agents processing your request…"):
                        result = api("POST", "/api/chat",
                                     {"ticket_id": ticket["id"], "message": user_msg},
                                     params={"user_id": st.session_state.user_id})

                    if result:
                        new_status = result.get("ticket_status", ticket["status"])
                        if new_status != ticket["status"]:
                            st.success(f"Status updated → {status_badge(new_status)}")
                        if result.get("auto_resolved"):
                            st.success("✅ Issue auto-resolved! Close the ticket or ask a follow-up.")
                        st.rerun()

    # ── TIMELINE TAB ──────────────────────────────────────────────────────────
    with timeline_tab:
        render_ticket_timeline(ticket["id"])


# ── ANALYTICS PAGE ─────────────────────────────────────────────────────────────

def page_analytics():
    st.title("📈 Analytics & Monitoring")

    tab1, tab2, tab3 = st.tabs(["Agent Performance", "System Metrics", "Audit Logs"])

    with tab1:
        st.subheader("Agent Performance")
        metrics = api("GET", "/api/analytics/agents")
        if metrics:
            df = pd.DataFrame(metrics)
            if not df.empty:
                col1, col2 = st.columns(2)
                with col1:
                    fig1 = px.bar(df, x="agent_name", y="resolved_tickets",
                                  title="Resolved Tickets by Agent", color="agent_name")
                    st.plotly_chart(fig1, use_container_width=True)
                with col2:
                    fig2 = px.bar(df, x="agent_name", y="total_interactions",
                                  title="Total Interactions by Agent", color="agent_name")
                    st.plotly_chart(fig2, use_container_width=True)
                st.dataframe(df, use_container_width=True)
        else:
            st.info("No agent data yet. Start chatting to generate metrics.")

    with tab2:
        st.subheader("System Metrics")
        data = api("GET", "/api/analytics/dashboard")
        if data:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Open", data["open_tickets"])
            c2.metric("In Progress", data["in_progress_tickets"])
            c3.metric("Resolved", data["resolved_tickets"])
            c4.metric("Closed", data["closed_tickets"])
            st.metric("Avg Resolution Time", f"{data['avg_resolution_hours']} hours")

    with tab3:
        st.subheader("Audit Logs")
        logs = api("GET", "/api/audit-logs", params={"limit": 100})
        if logs:
            df_logs = pd.DataFrame(logs)
            action_filter = st.multiselect("Filter by Action", df_logs["action"].unique())
            resource_filter = st.multiselect("Filter by Resource", df_logs["resource"].unique())
            if action_filter:
                df_logs = df_logs[df_logs["action"].isin(action_filter)]
            if resource_filter:
                df_logs = df_logs[df_logs["resource"].isin(resource_filter)]
            st.dataframe(df_logs, use_container_width=True)
        else:
            st.info("No audit logs yet.")


# ── GOVERNANCE PAGE ────────────────────────────────────────────────────────────

def page_governance():
    st.title("🏛️ Governance & Compliance")

    tab1, tab2 = st.tabs(["Audit Logs", "Policies"])

    with tab1:
        logs = api("GET", "/api/audit-logs", params={"limit": 200})
        if logs:
            df = pd.DataFrame(logs)
            col1, col2 = st.columns(2)
            with col1:
                action_filter = st.multiselect("Filter by Action", df["action"].unique())
            with col2:
                resource_filter = st.multiselect("Filter by Resource", df["resource"].unique())
            if action_filter:
                df = df[df["action"].isin(action_filter)]
            if resource_filter:
                df = df[df["resource"].isin(resource_filter)]

            st.dataframe(df, use_container_width=True)
            c1, c2 = st.columns(2)
            c1.metric("Total Logged Actions", len(df))
            c2.metric("Unique Action Types", df["action"].nunique())
        else:
            st.info("No audit logs yet.")

    with tab2:
        st.markdown("""
**1. Data Protection Policy**
- All passwords are SHA-256 hashed before storage
- No plaintext credentials stored anywhere

**2. Access Control**
- User-scoped ticket access (users see only their tickets)
- All actions are tied to a user ID in the audit log

**3. Audit Policy**
- Every user action (login, ticket create/update/close, message) is logged
- Logs include user ID, action type, resource, and timestamp

**4. Agent Governance**
- Triage agent classifies and routes — no sensitive actions
- Specialist agents respond only within their defined scope
- Resolution detection is keyword-based (deterministic, auditable)

**5. Ticket Lifecycle Control**
- Status transitions are enforced server-side
- Users can reopen tickets if resolution is unsatisfactory
""")


# ── HELP PAGE ─────────────────────────────────────────────────────────────────

def page_help():
    st.title("❓ Help & User Manual")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Getting Started", "Ticket Lifecycle", "Multi-Agent System", "Troubleshooting", "Contact"
    ])

    # ── Getting Started ────────────────────────────────────────────────────────
    with tab1:
        st.header("Getting Started")

        st.subheader("1. Create an Account")
        st.markdown("""
- On the login page, click the **Register** tab
- Fill in your **Username**, **Email**, **Password**, and **Full Name**
- Click **Register** — then log in with your email and password
""")

        st.subheader("2. Raise a Support Ticket")
        st.markdown("""
- Go to the **Chat** page from the sidebar
- Click **➕ New Ticket**
- Enter a clear **title** and detailed **description** of your issue
- Select a **priority** level: Low / Medium / High / Critical
- Click **Create Ticket**

> The system will immediately assign the right agent and generate an initial response — no waiting required.
""")

        st.subheader("3. Chat with the Agent")
        st.markdown("""
- Open any ticket from the sidebar list
- Read the agent's initial analysis in the **Chat** tab
- Type follow-up questions or additional details and click **Send Message ➤**
- The multi-agent pipeline will process your message and reply
""")

        st.subheader("4. Close or Reopen a Ticket")
        st.markdown("""
- When your issue is resolved, click **✅ Close Ticket**
- If the problem persists after closure, click **🔄 Reopen**
- A reopened ticket goes back to **In Progress** and the agent will continue working
""")

    # ── Ticket Lifecycle ───────────────────────────────────────────────────────
    with tab2:
        st.header("Ticket Lifecycle")

        st.markdown("""
Every ticket passes through four statuses:

| Status | Icon | Meaning |
|---|---|---|
| **Open** | 🔵 | Ticket just created, being picked up by the agent |
| **In Progress** | 🟡 | Agent is actively analyzing and working on the issue |
| **Resolved** | 🟢 | Agent provided a solution (auto-detected or manually set) |
| **Closed** | ⚫ | User confirmed the issue is resolved |

**Lifecycle flow:**
```
Ticket Created (🔵 Open)
        ↓  Agent assigned automatically
In Progress (🟡)  ←──────────────────────┐
        ↓  Agent generates response       │
  Resolution check                        │ User reopens
        ↓ resolved?                       │
   Yes ──→ Resolved (🟢)                 │
              ↓  User closes             │
          Closed (⚫) ────────────────────┘
```

**Automatic resolution** happens when the agent's response contains a clear solution or step-by-step fix.
You can always **reopen** a closed ticket if the issue returns.
""")

        st.subheader("Ticket Timeline")
        st.markdown("""
Click the **🕐 Timeline** tab inside any ticket to see a full audit trail:
- When the ticket was created
- Which agent was assigned and when
- When the agent started working
- Each response and resolution event
- When the ticket was closed or reopened
""")

    # ── Multi-Agent System ─────────────────────────────────────────────────────
    with tab3:
        st.header("How the Multi-Agent System Works")

        st.markdown("""
Every message you send (including ticket creation) runs through a **3-step agent pipeline**:

### Step 1 — 🔀 Triage Agent
- Reads your message, ticket title, and description
- Classifies the issue type and urgency (Low / Medium / High / Critical)
- Routes to the most appropriate specialist agent

### Step 2 — 🤖 Specialist Agent
- Receives the classified issue and full conversation history
- Generates a contextual, domain-specific response
- Available specialists:

| Agent | Icon | Handles |
|---|---|---|
| Technical Support | 🔧 | Bugs, errors, crashes, API issues |
| Billing Support | 💳 | Payments, invoices, refunds, subscriptions |
| HR Support | 👥 | Leave, benefits, payroll, policies |
| Sales Support | 🛒 | Pricing, demos, product info, quotes |
| Security Support | 🔒 | Passwords, fraud, account security |
| General Support | 💬 | All other queries |

### Step 3 — ✅ Resolution Checker
- Analyzes the specialist's response
- Detects whether the response constitutes a resolution
- Automatically updates ticket status to **Resolved** if applicable

> Go to the **Agents** page to explore each agent's full capabilities and trigger keywords.
""")

    # ── Troubleshooting ────────────────────────────────────────────────────────
    with tab4:
        st.header("Troubleshooting")

        with st.expander("❌ 'Please fill in all fields' on Register"):
            st.markdown("""
All four fields are required: **Username**, **Email**, **Password**, and **Full Name**.
Make sure none are blank before clicking Register.
Username must be alphanumeric (letters and numbers only, no spaces or symbols).
""")

        with st.expander("❌ Cannot log in"):
            st.markdown("""
- Use your **email address** (not username) to log in
- Check that Caps Lock is off
- If you forgot your password, contact support to reset it
""")

        with st.expander("❌ Ticket creation hangs or is slow"):
            st.markdown("""
Ticket creation triggers the AI agent immediately, which involves an LLM call.
This typically takes 5–30 seconds depending on the model and hardware.
If it takes longer than 2 minutes, check that Ollama is running:
```
ollama list
ollama run llama3.2
```
""")

        with st.expander("❌ Agent response says 'AI service unavailable'"):
            st.markdown("""
Ollama is not running or not reachable. Start it with:
```
ollama serve
```
Then verify the model is available:
```
ollama list
```
The default model is `llama3.2:latest`. You can change it by setting `OLLAMA_MODEL` in your `.env` file.
""")

        with st.expander("❌ API Error 500 on Dashboard"):
            st.markdown("""
The database schema may be outdated. Stop the backend, delete the database file, and restart:
```
# Stop backend first, then:
del crewai_customer_support.db   # Windows
python backend.py
```
The backend will recreate the database with the correct schema on startup.
""")

        with st.expander("❌ Ticket stuck in 'In Progress'"):
            st.markdown("""
If the agent response didn't trigger auto-resolution, you can:
1. Send a follow-up message — the agent may resolve it in the next response
2. Manually close the ticket using **✅ Close Ticket** if you're satisfied
3. Reopen it with **🔄 Reopen** if you need more help
""")

        with st.expander("❌ Dashboard shows 0 for everything"):
            st.markdown("""
No tickets or users have been created yet. Register a user, create a ticket, and the dashboard will populate.
""")

    # ── Contact ────────────────────────────────────────────────────────────────
    with tab5:
        st.header("Contact & Support")

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("📧 Email")
            st.write("support@crewai-support.com")

            st.subheader("📞 Phone")
            st.write("+1-800-SUPPORT")
            st.caption("Monday–Friday, 9 AM – 6 PM EST")

        with col2:
            st.subheader("🐛 Report a Bug")
            st.write("bugs@crewai-support.com")

            st.subheader("💡 Feature Request")
            st.write("features@crewai-support.com")

        st.markdown("---")
        st.subheader("About This System")
        st.markdown("""
| Component | Technology |
|---|---|
| Backend | FastAPI + SQLite |
| Frontend | Streamlit |
| AI Engine | Ollama (local LLM) |
| Default Model | llama3.2:latest |
| Agent Framework | CrewAI-style multi-agent pipeline |
| Version | 2.0.0 |
""")


# ── MAIN ───────────────────────────────────────────────────────────────────────

def main():
    if not backend_healthy():
        st.error("⚠️ Backend is not running. Start it with: `python backend.py`")
        st.stop()

    with st.sidebar:
        st.title("🤖 CrewAI Support")
        st.markdown("---")

        if st.session_state.user_id:
            st.success(f"👤 **{st.session_state.username}**")
            page = st.radio(
                "Navigate",
                ["Dashboard", "Chat", "Agents", "Analytics", "Governance", "Help"],
                label_visibility="collapsed",
            )
            st.markdown("---")
            if st.button("🚪 Logout", use_container_width=True):
                for k in ["user_id", "username", "current_ticket_id"]:
                    st.session_state[k] = None
                st.rerun()
        else:
            page = "Login"

    if page == "Login":
        page_login()
    elif page == "Dashboard":
        page_dashboard()
    elif page == "Chat":
        page_chat()
    elif page == "Agents":
        page_agents()
    elif page == "Analytics":
        page_analytics()
    elif page == "Governance":
        page_governance()
    elif page == "Help":
        page_help()


if __name__ == "__main__":
    main()
