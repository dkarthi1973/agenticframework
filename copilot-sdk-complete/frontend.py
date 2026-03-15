"""
Copilot SDK Customer Support System - Enhanced Frontend
"""

import streamlit as st
import requests
from datetime import datetime
from typing import Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

API_BASE_URL = "http://localhost:8003"
st.set_page_config(
    page_title="Copilot SDK Support System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Session state ──────────────────────────────────────────────────────────────
for key, default in [
    ("user_id", None), ("username", None),
    ("current_ticket", None), ("show_new_ticket", False),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ── Utility ────────────────────────────────────────────────────────────────────
def make_api_call(method: str, endpoint: str, data: dict = None, params: dict = None):
    try:
        url = f"{API_BASE_URL}{endpoint}"
        headers = {"Content-Type": "application/json"}
        if method == "GET":
            response = requests.get(url, params=params, headers=headers)
        elif method == "POST":
            response = requests.post(url, json=data, params=params, headers=headers)
        elif method == "PUT":
            response = requests.put(url, json=data, params=params, headers=headers)
        else:
            return None
        if response.status_code in [200, 201]:
            return response.json()
        else:
            st.error(f"API Error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        st.error(f"Connection Error: {str(e)}")
        return None

def check_api_health():
    try:
        r = requests.get(f"{API_BASE_URL}/health", timeout=2)
        return r.status_code == 200
    except:
        return False

def status_badge(status: str) -> str:
    colors = {"open": "🟢", "closed": "🔴", "in_progress": "🟡", "resolved": "🔵"}
    return f"{colors.get(status, '⚪')} {status.upper()}"

def priority_badge(priority: str) -> str:
    colors = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
    return f"{colors.get(priority, '⚪')} {priority.upper()}"

# ── Login / Register ────────────────────────────────────────────────────────────
def page_login():
    st.title("🤖 Copilot SDK Customer Support")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("---")
        tab1, tab2 = st.tabs(["Login", "Register"])

        with tab1:
            st.subheader("Login to Your Account")
            login_email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            if st.button("Login", use_container_width=True, type="primary"):
                if login_email and password:
                    result = make_api_call("POST", "/api/login", {"email": login_email, "password": password})
                    if result:
                        st.session_state.user_id = result["id"]
                        st.session_state.username = result["username"]
                        st.success(f"Welcome back, {result['username']}!")
                        st.rerun()
                else:
                    st.warning("Please enter both email and password")

        with tab2:
            st.subheader("Create New Account")
            reg_username = st.text_input("Username (alphanumeric only)", key="reg_username")
            reg_email = st.text_input("Email", key="reg_email")
            reg_password = st.text_input("Password (min 6 chars)", type="password", key="reg_password")
            reg_fullname = st.text_input("Full Name", key="reg_fullname")
            if st.button("Register", use_container_width=True, type="primary"):
                if all([reg_username, reg_email, reg_password, reg_fullname]):
                    result = make_api_call("POST", "/api/users", {
                        "username": reg_username, "email": reg_email,
                        "password": reg_password, "full_name": reg_fullname
                    })
                    if result:
                        st.success("Account created! Please login.")
                else:
                    st.warning("Please fill in all fields")

# ── Dashboard ──────────────────────────────────────────────────────────────────
def page_dashboard():
    st.title("📊 Dashboard")

    dashboard = make_api_call("GET", "/api/analytics/dashboard")
    breakdown = make_api_call("GET", "/api/analytics/tickets-breakdown")

    if dashboard:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Users", dashboard["total_users"])
        c2.metric("Total Tickets", dashboard["total_tickets"])
        c3.metric("Open Tickets", dashboard["open_tickets"])
        c4.metric("Closed Tickets", dashboard["closed_tickets"])

    st.markdown("---")

    if breakdown:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Tickets by Status")
            if breakdown["by_status"]:
                df_s = pd.DataFrame(breakdown["by_status"])
                fig = px.pie(df_s, names="label", values="count", title="Ticket Status Distribution",
                             color_discrete_sequence=px.colors.qualitative.Set2)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No ticket data yet.")
        with col2:
            st.subheader("Tickets by Priority")
            if breakdown["by_priority"]:
                df_p = pd.DataFrame(breakdown["by_priority"])
                priority_order = ["critical", "high", "medium", "low"]
                df_p["label"] = df_p["label"].astype(str)
                df_p["_order"] = df_p["label"].apply(
                    lambda x: priority_order.index(x) if x in priority_order else 99
                )
                df_p = df_p.sort_values("_order").drop(columns=["_order"])
                full_color_map = {"critical": "#d62728", "high": "#ff7f0e", "medium": "#ffbb78", "low": "#2ca02c"}
                color_map = {k: v for k, v in full_color_map.items() if k in df_p["label"].values}
                fig2 = px.bar(df_p, x="label", y="count", title="Tickets by Priority",
                              color="label", color_discrete_map=color_map)
                fig2.update_layout(showlegend=False)
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No ticket data yet.")

    st.markdown("---")
    st.subheader("Agent Performance Overview")
    metrics = make_api_call("GET", "/api/analytics/agents")
    if metrics:
        df_m = pd.DataFrame(metrics)
        if not df_m.empty:
            fig3 = px.bar(df_m, x="agent_name", y="total_interactions",
                          title="Total Interactions by Agent",
                          color="agent_name", color_discrete_sequence=px.colors.qualitative.Pastel)
            fig3.update_layout(showlegend=False)
            st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("No agent metrics yet. Start chatting to generate data.")

# ── Chat ───────────────────────────────────────────────────────────────────────
def page_chat():
    st.title("💬 Chat with Support Agents")

    col_left, col_right = st.columns([1, 3])

    with col_left:
        st.subheader("My Tickets")
        if st.button("➕ New Ticket", use_container_width=True, type="primary"):
            st.session_state.show_new_ticket = True

        if st.session_state.show_new_ticket:
            with st.form("new_ticket_form"):
                title = st.text_input("Title (min 5 chars)")
                description = st.text_area("Description (min 10 chars)")
                priority = st.selectbox("Priority", ["low", "medium", "high", "critical"])
                if st.form_submit_button("Create Ticket"):
                    if title and description:
                        result = make_api_call(
                            "POST", "/api/tickets",
                            {"title": title, "description": description, "priority": priority},
                            {"user_id": st.session_state.user_id}
                        )
                        if result:
                            st.session_state.current_ticket = result["id"]
                            st.session_state.show_new_ticket = False
                            st.success(f"Ticket #{result['id']} created!")
                            st.rerun()

        # List all tickets for this user
        tickets = make_api_call("GET", "/api/tickets", params={"user_id": st.session_state.user_id, "limit": 50})
        if tickets:
            st.markdown("---")
            for t in tickets:
                label = f"#{t['id']} {t['title'][:22]}{'…' if len(t['title'])>22 else ''}"
                badge = "🟢" if t["status"] == "open" else "🔴"
                btn_type = "primary" if st.session_state.current_ticket == t["id"] else "secondary"
                if st.button(f"{badge} {label}", key=f"ticket_{t['id']}", use_container_width=True, type=btn_type):
                    st.session_state.current_ticket = t["id"]
                    st.rerun()
        else:
            st.caption("No tickets yet. Create one to get started.")

    with col_right:
        if not st.session_state.current_ticket:
            st.info("👈 Select a ticket or create a new one to start chatting.")
            return

        ticket = make_api_call("GET", f"/api/tickets/{st.session_state.current_ticket}")
        if not ticket:
            return

        # Ticket header
        hcol1, hcol2, hcol3, hcol4 = st.columns([3, 1, 1, 1])
        with hcol1:
            st.subheader(f"Ticket #{ticket['id']}: {ticket['title']}")
        with hcol2:
            st.markdown(f"**Status:** {status_badge(ticket['status'])}")
        with hcol3:
            st.markdown(f"**Priority:** {priority_badge(ticket['priority'])}")
        with hcol4:
            st.markdown(f"**Agent:** 🤖 {ticket.get('assigned_agent','general').title()}")

        # Close / Reopen button
        if ticket["status"] == "open":
            if st.button("✅ Close Ticket", key="close_ticket"):
                make_api_call("PUT", f"/api/tickets/{ticket['id']}",
                              {"status": "closed"},
                              {"user_id": st.session_state.user_id})
                st.success("Ticket closed.")
                st.rerun()
        else:
            if st.button("🔄 Reopen Ticket", key="reopen_ticket"):
                make_api_call("PUT", f"/api/tickets/{ticket['id']}",
                              {"status": "open"},
                              {"user_id": st.session_state.user_id})
                st.success("Ticket reopened.")
                st.rerun()

        st.markdown(f"**Description:** {ticket['description']}")
        st.markdown("---")

        # Chat history
        st.subheader("Conversation")
        messages = make_api_call("GET", f"/api/tickets/{ticket['id']}/messages")
        if messages:
            for msg in messages:
                with st.chat_message("user"):
                    st.markdown(msg["content"])
                    st.caption(msg.get("created_at", "")[:19])
                if msg.get("agent_response"):
                    with st.chat_message("assistant"):
                        st.markdown(msg["agent_response"])
        else:
            st.caption("No messages yet. Send your first message below.")

        st.markdown("---")

        # Send message (only if ticket is open)
        if ticket["status"] == "open":
            user_message = st.text_area("Your message:", height=100, key="chat_input")
            if st.button("Send Message ▶", use_container_width=True, type="primary"):
                if user_message.strip():
                    with st.spinner("Getting agent response..."):
                        result = make_api_call(
                            "POST", "/api/chat",
                            {"ticket_id": ticket["id"], "message": user_message},
                            {"user_id": st.session_state.user_id}
                        )
                    if result:
                        st.rerun()
                else:
                    st.warning("Please enter a message.")
        else:
            st.warning("This ticket is closed. Reopen it to send more messages.")

# ── Analytics ──────────────────────────────────────────────────────────────────
def page_analytics():
    st.title("📈 Analytics & Monitoring")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Agent Status", "Agent Performance", "Ticket Analytics", "System Metrics", "Audit Logs"])

    with tab1:
        st.subheader("Live Agent Status")
        status = make_api_call("GET", "/api/agents/status")
        if status:
            ready = status.get("router_ready", False)
            total = status.get("total_initialized", 0)
            agents = status.get("agents", [])
            assignments = status.get("active_ticket_assignments", {})

            c1, c2, c3 = st.columns(3)
            c1.metric("Router Ready", "Yes" if ready else "No")
            c2.metric("Agents Initialized", f"{total} / {len(agents)}")
            c3.metric("Active Ticket Assignments", len(assignments))

            if assignments:
                st.markdown("**Current Sticky Assignments:**")
                assign_df = pd.DataFrame([
                    {"Ticket ID": tid, "Assigned Agent": atype}
                    for tid, atype in assignments.items()
                ])
                st.dataframe(assign_df, use_container_width=True)

            st.markdown("---")
            st.markdown("**Agent Initialization Status:**")
            cols = st.columns(4)
            for i, agent in enumerate(agents):
                with cols[i % 4]:
                    icon = "🟢" if agent["initialized"] else "🔴"
                    st.markdown(f"{icon} **{agent['name'].title()}**")
                    st.caption(agent["role"])
                    st.caption(f"Model: {agent['model']}")
                    if agent.get("sticky_tickets"):
                        st.caption(f"Tickets: {agent['sticky_tickets']}")
        else:
            st.warning("Could not reach agent status endpoint. Is the backend running?")

        if st.button("Refresh Status"):
            st.rerun()

    with tab2:
        st.subheader("Agent Performance")
        metrics = make_api_call("GET", "/api/analytics/agents")
        if metrics:
            df = pd.DataFrame(metrics)
            if df.empty:
                st.info("No agent data yet.")
            else:
                c1, c2 = st.columns(2)
                with c1:
                    fig1 = px.bar(df, x="agent_name", y="total_interactions",
                                  title="Total Interactions by Agent",
                                  color="agent_name", color_discrete_sequence=px.colors.qualitative.Set2)
                    fig1.update_layout(showlegend=False)
                    st.plotly_chart(fig1, use_container_width=True)
                with c2:
                    fig2 = px.bar(df, x="agent_name", y="resolved_tickets",
                                  title="Resolved Tickets by Agent",
                                  color="agent_name", color_discrete_sequence=px.colors.qualitative.Pastel)
                    fig2.update_layout(showlegend=False)
                    st.plotly_chart(fig2, use_container_width=True)
                st.dataframe(df[["agent_name","total_interactions","resolved_tickets","avg_response_time","satisfaction_score"]],
                             use_container_width=True)
        else:
            st.info("No agent metrics yet. Start chatting to generate data.")

    with tab3:
        st.subheader("Ticket Analytics")
        breakdown = make_api_call("GET", "/api/analytics/tickets-breakdown")
        if breakdown:
            c1, c2 = st.columns(2)
            with c1:
                if breakdown["by_status"]:
                    df_s = pd.DataFrame(breakdown["by_status"])
                    fig = px.pie(df_s, names="label", values="count", title="By Status",
                                 color_discrete_sequence=px.colors.qualitative.Safe)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No ticket data yet.")
            with c2:
                if breakdown["by_priority"]:
                    df_p = pd.DataFrame(breakdown["by_priority"])
                    df_p["label"] = df_p["label"].astype(str)
                    priority_order = ["critical", "high", "medium", "low"]
                    df_p["_order"] = df_p["label"].apply(
                        lambda x: priority_order.index(x) if x in priority_order else 99
                    )
                    df_p = df_p.sort_values("_order").drop(columns=["_order"])
                    full_color_map = {"critical":"#d62728","high":"#ff7f0e","medium":"#ffbb78","low":"#2ca02c"}
                    color_map = {k: v for k, v in full_color_map.items() if k in df_p["label"].values}
                    fig2 = px.bar(df_p, x="label", y="count", title="By Priority",
                                  color="label", color_discrete_map=color_map)
                    fig2.update_layout(showlegend=False)
                    st.plotly_chart(fig2, use_container_width=True)
                else:
                    st.info("No ticket data yet.")
            if breakdown["by_agent"]:
                df_a = pd.DataFrame(breakdown["by_agent"])
                fig3 = px.bar(df_a, x="label", y="count", title="Tickets Handled by Agent",
                              color="label", color_discrete_sequence=px.colors.qualitative.Vivid)
                fig3.update_layout(showlegend=False)
                st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("No ticket breakdown data available.")

    with tab4:
        st.subheader("System Metrics")
        dashboard = make_api_call("GET", "/api/analytics/dashboard")
        if dashboard:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Users", dashboard["total_users"])
            c2.metric("Total Tickets", dashboard["total_tickets"])
            c3.metric("Open Tickets", dashboard["open_tickets"])
            c4.metric("Closed Tickets", dashboard["closed_tickets"])
            st.markdown("---")
            st.metric("Avg Resolution Time (hrs)", dashboard.get("avg_resolution_time", "N/A"))
        else:
            st.info("Could not load system metrics.")

    with tab5:
        st.subheader("Audit Logs")
        logs = make_api_call("GET", "/api/audit-logs", params={"limit": 100})
        if logs:
            df_logs = pd.DataFrame(logs)
            c1, c2 = st.columns(2)
            with c1:
                action_filter = st.multiselect("Filter by Action", df_logs["action"].unique())
            with c2:
                resource_filter = st.multiselect("Filter by Resource", df_logs["resource"].unique())
            filtered = df_logs.copy()
            if action_filter:
                filtered = filtered[filtered["action"].isin(action_filter)]
            if resource_filter:
                filtered = filtered[filtered["resource"].isin(resource_filter)]
            st.dataframe(filtered[["timestamp","action","resource","details","user_id"]],
                         use_container_width=True)
        else:
            st.info("No audit logs yet.")

# ── Governance ─────────────────────────────────────────────────────────────────
def page_governance():
    st.title("🏛️ Governance & Compliance")

    tab1, tab2, tab3 = st.tabs(["Audit Logs", "User Activity", "Policies"])

    with tab1:
        st.subheader("Audit Log Explorer")
        logs = make_api_call("GET", "/api/audit-logs", params={"limit": 200})
        if not logs:
            st.info("No audit logs recorded yet.")
        else:
            df = pd.DataFrame(logs)
            df["timestamp"] = pd.to_datetime(df["timestamp"])

            # Summary metrics
            c1, c2, c3 = st.columns(3)
            c1.metric("Total Log Entries", len(df))
            c2.metric("Unique Action Types", df["action"].nunique())
            c3.metric("Active Users", df["user_id"].nunique())

            st.markdown("---")

            # Action timeline chart
            st.subheader("Action Timeline")
            df["date"] = df["timestamp"].dt.date
            timeline = df.groupby(["date","action"]).size().reset_index(name="count")
            if not timeline.empty:
                fig = px.bar(timeline, x="date", y="count", color="action",
                             title="Actions Over Time",
                             color_discrete_sequence=px.colors.qualitative.Set3)
                st.plotly_chart(fig, use_container_width=True)

            st.markdown("---")

            # Filters and table
            c1, c2 = st.columns(2)
            with c1:
                action_filter = st.multiselect("Filter by Action", sorted(df["action"].unique()))
            with c2:
                resource_filter = st.multiselect("Filter by Resource", sorted(df["resource"].unique()))

            filtered = df.copy()
            if action_filter:
                filtered = filtered[filtered["action"].isin(action_filter)]
            if resource_filter:
                filtered = filtered[filtered["resource"].isin(resource_filter)]

            st.dataframe(
                filtered[["timestamp","action","resource","details","user_id"]].sort_values("timestamp", ascending=False),
                use_container_width=True
            )

            # Export
            csv = filtered.to_csv(index=False)
            st.download_button("⬇️ Export as CSV", csv, "audit_logs.csv", "text/csv")

    with tab2:
        st.subheader("User Activity Summary")
        logs = make_api_call("GET", "/api/audit-logs", params={"limit": 500})
        if logs:
            df = pd.DataFrame(logs)
            df = df[df["user_id"].notna()]
            if df.empty:
                st.info("No user activity data.")
            else:
                user_activity = df.groupby("user_id")["action"].value_counts().reset_index(name="count")
                user_totals = df.groupby("user_id").size().reset_index(name="total_actions")

                st.subheader("Total Actions per User")
                fig = px.bar(user_totals, x="user_id", y="total_actions",
                             title="Actions per User", color="user_id",
                             color_discrete_sequence=px.colors.qualitative.Pastel)
                fig.update_layout(showlegend=False, xaxis_title="User ID")
                st.plotly_chart(fig, use_container_width=True)

                st.subheader("Action Breakdown by User")
                st.dataframe(user_activity, use_container_width=True)
        else:
            st.info("No activity data available.")

    with tab3:
        st.subheader("Governance Policies")
        col1, col2 = st.columns(2)
        with col1:
            st.success("✅ Data Protection — Compliant")
            st.success("✅ Access Control — Implemented")
            st.success("✅ Audit Logging — Active")
        with col2:
            st.success("✅ Encryption — Enabled")
            st.success("✅ Backup — Configured")
            st.success("✅ Incident Response — Ready")

        st.markdown("---")
        st.markdown("""
**1. Data Protection Policy**
- All user data is encrypted at rest and in transit
- Access is restricted to authorized personnel

**2. Access Control Policy**
- Role-based access control (RBAC)
- Session timeout after 30 minutes of inactivity

**3. Audit Policy**
- All actions logged with timestamp and user ID
- Audit logs retained for 1 year

**4. Incident Response Policy**
- Security incidents reported within 24 hours
- Root cause analysis performed and corrective actions implemented
        """)

# ── Help ───────────────────────────────────────────────────────────────────────
def page_help():
    st.title("❓ Help & User Manual")
    tab1, tab2, tab3, tab4 = st.tabs(["Getting Started", "Multi-Agent System", "FAQ", "Troubleshooting"])

    with tab1:
        st.header("Getting Started")
        st.markdown("""
**1. Register & Login**
- Go to **Register** tab → fill in username *(alphanumeric only)*, email, password *(min 6 chars)*, full name
- Login using your **email** and password

**2. Create a Support Ticket**
- Go to **Chat** page → click **➕ New Ticket**
- Enter a title *(min 5 chars)*, description *(min 10 chars)*, and priority level
- Click **Create Ticket** — your ticket appears in the left panel

**3. Chat with an AI Agent**
- Select your ticket from the left panel
- Type your message and click **Send Message ▶**
- The system automatically routes to the most suitable specialist agent
- Follow-up messages in the same ticket go to the **same agent** for continuity

**4. Close or Reopen a Ticket**
- Click **✅ Close Ticket** once your issue is resolved
- Click **🔄 Reopen Ticket** if you need further help

**5. Track Analytics**
- **Analytics** page → Agent Performance, Ticket Analytics, System Metrics, Audit Logs

**6. Governance & Compliance**
- **Governance** page → audit timeline, user activity summary, CSV export, policies
        """)

    with tab2:
        st.header("Multi-Agent System")
        st.info("This system uses **GitHub Copilot SDK** with **GPT-4.1** to power 8 specialized AI agents working together.")

        st.subheader("The 8 Agents")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
**🔀 Router Agent**
Reads every incoming message and classifies it into the correct support category. Responds with a single word: `technical`, `billing`, `hr`, `sales`, `security`, or `general`.

**🛡️ Supervisor Agent**
A senior-level agent that automatically reviews specialist responses. Steps in when a response is too short or uncertain — e.g. contains *"I don't know"*, *"I'm unable to help"* — and rewrites it to be more complete.
            """)
        with col2:
            st.markdown("""
**🔧 Technical Agent** — Software errors, bugs, crashes, installation, performance

**💳 Billing Agent** — Payments, invoices, refunds, subscriptions, pricing disputes

**👥 HR Agent** — Benefits, leave, payroll, employment policies, career queries

**📦 Sales Agent** — Product info, pricing, demos, new customer onboarding

**🔒 Security Agent** — Account security, passwords, fraud, breach concerns

**💬 General Agent** — General inquiries, FAQs, account info, redirects
            """)

        st.subheader("How a Message Flows")
        st.code("""
User Message
     │
     ▼
 Router Agent ──► Classifies category
     │            (technical / billing / hr / sales / security / general)
     ▼
 Sticky Check ──► Same ticket? → reuse assigned agent
     │            (unless topic has shifted)
     ▼
 Context Build ──► Last 6 conversation exchanges injected into prompt
     │
     ▼
 Specialist Agent ──► Generates response with full conversation context
     │
     ▼
 Escalation Check ──► Response too short or uncertain?
     │                        │
     │                  YES ──▼
     │            Supervisor Agent ──► Rewrites with complete answer
     │                                        │
     └────────────────────────────────────────┘
                          │
                          ▼
               Response returned to user
               Agent metrics updated
               Audit log recorded
        """, language="text")

        st.subheader("Key Behaviours")
        st.table({
            "Feature": [
                "Sticky Routing",
                "Topic Shift Detection",
                "Conversation History",
                "Supervisor Escalation",
                "Ticket Release",
                "Timeout Handling",
            ],
            "Description": [
                "Follow-up messages in the same ticket always go to the same agent for continuity",
                "If your message changes topic (e.g. technical → billing), the router reassigns automatically",
                "Agents receive the last 6 exchanges as context so responses are coherent and relevant",
                "Responses under 60 chars or containing uncertainty phrases trigger the supervisor automatically",
                "Closing a ticket clears the agent assignment — next message on a reopened ticket starts fresh",
                "If an agent takes too long, a graceful message is returned instead of an error",
            ],
        })

    with tab3:
        st.header("Frequently Asked Questions")
        faqs = [
            (
                "How does the system decide which agent to use?",
                "The Router Agent reads your message and classifies it into one of 6 categories: technical, billing, hr, sales, security, or general. The matching specialist agent then handles your request."
            ),
            (
                "Why does my follow-up message go to the same agent?",
                "Sticky routing keeps you with the same specialist throughout a ticket. If your topic changes, the system detects this and reassigns automatically."
            ),
            (
                "What is the Supervisor Agent?",
                "The Supervisor Agent acts as a senior support lead. It automatically reviews weak responses and rewrites them. You never interact with it directly — it works in the background."
            ),
            (
                "Does the agent remember previous messages?",
                "Yes. Each message includes the last 6 exchanges from your ticket as context, so the agent understands the full conversation."
            ),
            (
                "Can I have multiple tickets open at the same time?",
                "Yes. All your tickets are listed in the left panel of the Chat page, each with its own agent assignment and history."
            ),
            (
                "Can I reopen a closed ticket?",
                "Yes — select the ticket and click 🔄 Reopen Ticket. A fresh agent assignment will be made."
            ),
            (
                "Where can I see which agent handled my ticket?",
                "The ticket header in the Chat page shows the assigned agent. Governance → Audit Logs also records every agent assignment and escalation."
            ),
            (
                "Can I export audit logs?",
                "Yes — Governance page → Audit Logs tab → click ⬇️ Export as CSV."
            ),
        ]
        for q, a in faqs:
            with st.expander(q):
                st.write(a)

    with tab4:
        st.header("Troubleshooting")
        st.markdown("""
**Backend not starting**
- Run `python backend.py` and wait for `Uvicorn running on http://0.0.0.0:8003`
- The Copilot SDK agents initialize on startup — this may take a few seconds
- Check the backend terminal for any `initialized` log messages per agent

**Registration fails**
- Username must be **alphanumeric only** (no dots, underscores, or hyphens)
- Password must be at least **6 characters**
- Email must be a valid format (e.g. user@example.com)

**Chat gets no response / timeout**
- Ensure you are **logged into GitHub Copilot** locally (VS Code Copilot or `gh auth login`)
- Check backend console — each agent logs `Copilot agent 'X' initialized` on startup
- If agents timed out, restart the backend with `python backend.py`

**Escalation not showing in audit logs**
- Escalations are recorded as `AGENT_ESCALATED` in Governance → Audit Logs
- If none appear, responses have been good quality (no escalation triggers fired)

**Ticket stuck on wrong agent**
- Close and reopen the ticket — this clears the sticky routing assignment
- The next message will be re-routed from scratch by the Router Agent

**Port already in use**
- Backend: `netstat -ano | findstr :8003` → `taskkill /PID <pid> /F`
- Frontend: `streamlit run frontend.py --server.port 8502`

**Database reset**
- Delete `copilot-sdk_customer_support.db` to wipe all data
- Restart the backend — all tables are recreated automatically
        """)

# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    if not check_api_health():
        st.error("⚠️ Backend API is not running! Please start it: `python backend.py`")
        st.stop()

    with st.sidebar:
        st.title("🤖 Copilot SDK Support")
        st.markdown("---")
        if st.session_state.user_id:
            st.success(f"👤 **{st.session_state.username}**")
            page = st.radio("Navigation", ["Dashboard", "Chat", "Analytics", "Governance", "Help"],
                            label_visibility="collapsed")
            st.markdown("---")
            if st.button("🚪 Logout", use_container_width=True):
                st.session_state.user_id = None
                st.session_state.username = None
                st.session_state.current_ticket = None
                st.rerun()
        else:
            page = "Login"

    pages = {
        "Login": page_login,
        "Dashboard": page_dashboard,
        "Chat": page_chat,
        "Analytics": page_analytics,
        "Governance": page_governance,
        "Help": page_help,
    }
    pages.get(page, page_login)()

if __name__ == "__main__":
    main()
