"""
Customer Support System - Frontend
Streamlit UI: chat, ticket management, analytics, governance
"""

import streamlit as st
import requests
from datetime import datetime
from typing import Optional
import pandas as pd
import plotly.express as px

# ============================================================================
# CONFIGURATION
# ============================================================================

API_BASE_URL = "http://localhost:8001"
st.set_page_config(
    page_title="Customer Support System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# SESSION STATE
# ============================================================================

defaults = {
    "user_id": None,
    "username": None,
    "current_ticket": None,
    "show_new_ticket": False,
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def make_api_call(method: str, endpoint: str, data: dict = None, params: dict = None):
    """Make API call to backend, returns parsed JSON or None on error"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        headers = {"Content-Type": "application/json"}
        timeout = 120 if endpoint == "/api/chat" else 30

        if method == "GET":
            response = requests.get(url, params=params, headers=headers, timeout=timeout)
        elif method == "POST":
            response = requests.post(url, json=data, params=params, headers=headers, timeout=timeout)
        elif method == "PUT":
            response = requests.put(url, json=data, params=params, headers=headers, timeout=timeout)
        else:
            return None

        if response.status_code in [200, 201]:
            return response.json()
        else:
            st.error(f"API Error {response.status_code}: {response.json().get('detail', response.text)}")
            return None
    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to backend. Is it running on port 8001?")
        return None
    except Exception as e:
        st.error(f"Request error: {e}")
        return None


def check_api_health():
    """Check if backend API is running"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=3)
        return response.status_code == 200
    except Exception:
        return False


PRIORITY_COLORS = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}
STATUS_COLORS = {"open": "🟡", "in_progress": "🔵", "resolved": "🟢", "closed": "⚫"}

# ============================================================================
# AUTHENTICATION
# ============================================================================

def page_login():
    """Login / Register page"""
    st.title("🤖 Customer Support System")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("---")
        tab1, tab2 = st.tabs(["Login", "Register"])

        with tab1:
            st.subheader("Login to Your Account")
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")

            if st.button("Login", use_container_width=True, type="primary"):
                if email and password:
                    result = make_api_call("POST", "/api/login", {
                        "email": email,
                        "password": password
                    })
                    if result:
                        st.session_state.user_id = result["id"]
                        st.session_state.username = result["username"]
                        st.success(f"Welcome back, {result['username']}!")
                        st.rerun()
                else:
                    st.warning("Please enter both email and password")

        with tab2:
            st.subheader("Create New Account")
            reg_username = st.text_input("Username (alphanumeric)", key="reg_username")
            reg_email = st.text_input("Email", key="reg_email")
            reg_password = st.text_input("Password (min 6 chars)", type="password", key="reg_password")
            reg_fullname = st.text_input("Full Name", key="reg_fullname")

            if st.button("Register", use_container_width=True, type="primary"):
                if all([reg_username, reg_email, reg_password, reg_fullname]):
                    result = make_api_call("POST", "/api/users", {
                        "username": reg_username,
                        "email": reg_email,
                        "password": reg_password,
                        "full_name": reg_fullname
                    })
                    if result:
                        st.success("Account created! Please login.")
                else:
                    st.warning("Please fill in all fields")

# ============================================================================
# DASHBOARD
# ============================================================================

def page_dashboard():
    """Dashboard with system overview"""
    st.title("📊 Dashboard")

    status_result = make_api_call("GET", "/api/system/status")
    if status_result:
        stats = status_result.get("stats", {})
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Users", stats.get("total_users", 0))
        col2.metric("Total Tickets", stats.get("total_tickets", 0))
        col3.metric("Total Messages", stats.get("total_messages", 0))
        col4.metric("Active Agents", stats.get("active_agents", 0))

        llm = status_result.get("llm_model", "unknown")
        if "unavailable" in llm:
            st.warning(f"⚠️ LLM: {llm} — responses will use fallback text")
        else:
            st.success(f"✅ LLM Model: **{llm}**")

    st.markdown("---")

    # Ticket status breakdown
    tickets = make_api_call("GET", "/api/tickets", params={"user_id": st.session_state.user_id, "limit": 100})
    if tickets:
        st.subheader("My Tickets Overview")
        status_counts = {}
        for t in tickets:
            status_counts[t["status"]] = status_counts.get(t["status"], 0) + 1

        col1, col2, col3, col4 = st.columns(4)
        col1.metric(f"{STATUS_COLORS['open']} Open", status_counts.get("open", 0))
        col2.metric(f"{STATUS_COLORS['in_progress']} In Progress", status_counts.get("in_progress", 0))
        col3.metric(f"{STATUS_COLORS['resolved']} Resolved", status_counts.get("resolved", 0))
        col4.metric(f"{STATUS_COLORS['closed']} Closed", status_counts.get("closed", 0))

    st.markdown("---")
    st.subheader("Agent Performance")

    metrics = make_api_call("GET", "/api/analytics/agents")
    if metrics:
        df = pd.DataFrame(metrics)
        if not df.empty:
            col1, col2 = st.columns(2)
            with col1:
                fig = px.bar(df, x="agent_name", y="total_interactions",
                             title="Total Interactions by Agent", color="agent_name")
                st.plotly_chart(fig, use_container_width=True)
            with col2:
                fig2 = px.bar(df, x="agent_name", y="resolved_tickets",
                              title="Resolved Tickets by Agent", color="agent_name")
                st.plotly_chart(fig2, use_container_width=True)
            st.dataframe(df, use_container_width=True)
    else:
        st.info("No agent metrics yet. Send some messages to generate data.")

# ============================================================================
# CHAT
# ============================================================================

def page_chat():
    """Ticket management and chat interface"""
    st.title("💬 Support Chat")

    col1, col2 = st.columns([1, 3])

    # ---- LEFT: Ticket List ----
    with col1:
        st.subheader("My Tickets")

        if st.button("➕ New Ticket", use_container_width=True, type="primary"):
            st.session_state.show_new_ticket = True

        if st.session_state.show_new_ticket:
            with st.form("new_ticket_form"):
                title = st.text_input("Title", placeholder="Brief summary of your issue")
                description = st.text_area("Description", placeholder="Describe your issue in detail...", height=100)
                priority = st.selectbox("Priority", ["low", "medium", "high", "critical"])
                col_s, col_c = st.columns(2)
                submitted = col_s.form_submit_button("Create", type="primary", use_container_width=True)
                cancelled = col_c.form_submit_button("Cancel", use_container_width=True)

                if submitted:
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
                    else:
                        st.warning("Please fill in title and description")
                if cancelled:
                    st.session_state.show_new_ticket = False
                    st.rerun()

        # Ticket list
        tickets = make_api_call("GET", "/api/tickets", params={"user_id": st.session_state.user_id})
        if tickets:
            st.markdown("---")
            for t in tickets:
                s = STATUS_COLORS.get(t["status"], "⚪")
                p = PRIORITY_COLORS.get(t["priority"], "")
                label = f"{s} #{t['id']} {t['title'][:22]}{'…' if len(t['title']) > 22 else ''}"
                is_active = t["id"] == st.session_state.current_ticket
                # Highlight active ticket
                help_text = f"Status: {t['status']} | Priority: {p} {t['priority']}"
                if st.button(label, key=f"ticket_btn_{t['id']}", use_container_width=True,
                             type="primary" if is_active else "secondary", help=help_text):
                    st.session_state.current_ticket = t["id"]
                    st.rerun()
        else:
            st.info("No tickets yet.")

    # ---- RIGHT: Chat Interface ----
    with col2:
        if not st.session_state.current_ticket:
            st.info("👈 Select a ticket from the list or create a new one to start chatting.")
            return

        ticket = make_api_call("GET", f"/api/tickets/{st.session_state.current_ticket}")
        if not ticket:
            st.error("Could not load ticket.")
            return

        # Ticket header
        st.subheader(f"#{ticket['id']}: {ticket['title']}")

        col_a, col_b, col_c, col_d = st.columns(4)
        col_a.metric("Status", f"{STATUS_COLORS.get(ticket['status'], '⚪')} {ticket['status']}")
        col_b.metric("Priority", f"{PRIORITY_COLORS.get(ticket['priority'], '')} {ticket['priority']}")
        col_c.metric("Agent", ticket["assigned_agent"])

        with col_d:
            if ticket["status"] not in ("closed",):
                if st.button("✅ Close Ticket", use_container_width=True):
                    result = make_api_call(
                        "PUT", f"/api/tickets/{ticket['id']}",
                        {"status": "closed"},
                        {"user_id": st.session_state.user_id}
                    )
                    if result:
                        st.success("Ticket closed.")
                        st.rerun()
            else:
                st.info("Ticket closed")

        st.caption(f"Created: {ticket['created_at'][:19]}  |  Updated: {ticket['updated_at'][:19]}")
        st.markdown("---")

        # Message history
        messages = make_api_call("GET", f"/api/tickets/{st.session_state.current_ticket}/messages")

        chat_area = st.container(height=400)
        with chat_area:
            if messages:
                for msg in messages:
                    with st.chat_message("user"):
                        st.write(msg["content"])
                        ts = msg["created_at"][:19] if msg["created_at"] else ""
                        st.caption(ts)
                    if msg["agent_response"]:
                        with st.chat_message("assistant", avatar="🤖"):
                            st.write(msg["agent_response"])
                            st.caption(f"Agent: {ticket['assigned_agent']}")
            else:
                st.info("No messages yet. Send your first message below.")

        st.markdown("---")

        # Send message form (disabled for closed tickets)
        if ticket["status"] == "closed":
            st.info("This ticket is closed. Create a new ticket to get further assistance.")
        else:
            with st.form("chat_form", clear_on_submit=True):
                user_message = st.text_area(
                    "Your message:",
                    height=80,
                    placeholder="Describe your issue, provide error messages, or ask a question..."
                )
                send_btn = st.form_submit_button("Send Message 📨", type="primary", use_container_width=True)

                if send_btn:
                    if user_message.strip():
                        with st.spinner("Agent is thinking..."):
                            result = make_api_call(
                                "POST", "/api/chat",
                                {"ticket_id": st.session_state.current_ticket, "message": user_message},
                                {"user_id": st.session_state.user_id}
                            )
                        if result:
                            st.rerun()  # Refresh to show updated history
                    else:
                        st.warning("Please enter a message before sending.")

# ============================================================================
# ANALYTICS
# ============================================================================

def page_analytics():
    """Analytics and monitoring page"""
    st.title("📈 Analytics & Monitoring")

    tab1, tab2, tab3 = st.tabs(["Agent Performance", "System Metrics", "Audit Logs"])

    with tab1:
        st.subheader("Agent Performance")
        metrics = make_api_call("GET", "/api/analytics/agents")
        if metrics:
            df = pd.DataFrame(metrics)
            if not df.empty:
                col1, col2 = st.columns(2)
                with col1:
                    fig1 = px.bar(df, x="agent_name", y="resolved_tickets",
                                  title="Resolved Tickets by Agent", color="agent_name")
                    st.plotly_chart(fig1, use_container_width=True)
                with col2:
                    fig2 = px.bar(df, x="agent_name", y="avg_response_time",
                                  title="Avg Response Time by Agent (seconds)", color="agent_name")
                    st.plotly_chart(fig2, use_container_width=True)
                st.dataframe(df, use_container_width=True)
        else:
            st.info("No agent metrics available yet.")

    with tab2:
        st.subheader("System Metrics")
        status_result = make_api_call("GET", "/api/system/status")
        if status_result:
            stats = status_result.get("stats", {})
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("System Status", status_result.get("status", "unknown").upper())
            col2.metric("Total Users", stats.get("total_users", 0))
            col3.metric("Total Tickets", stats.get("total_tickets", 0))
            col4.metric("Total Messages", stats.get("total_messages", 0))

            llm = status_result.get("llm_model", "unknown")
            if "unavailable" in llm:
                st.warning(f"⚠️ LLM: {llm}")
            else:
                st.success(f"✅ LLM Model active: **{llm}**")

            # Ollama model list
            models_result = make_api_call("GET", "/api/ollama/models")
            if models_result and models_result.get("models"):
                st.markdown("**Available Ollama Models:**")
                for m in models_result["models"]:
                    preferred = " ✅ (active)" if m == models_result.get("preferred") else ""
                    st.write(f"• `{m}`{preferred}")
            else:
                st.warning("No Ollama models found. Install Ollama and pull a model (e.g. `ollama pull llama3`).")

    with tab3:
        st.subheader("Audit Logs")
        logs_result = make_api_call("GET", "/api/analytics/audit-logs", params={"limit": 100})
        if logs_result and logs_result.get("logs"):
            df_logs = pd.DataFrame(logs_result["logs"])
            action_filter = st.multiselect("Filter by Action", sorted(df_logs["action"].unique().tolist()))
            if action_filter:
                df_logs = df_logs[df_logs["action"].isin(action_filter)]
            st.dataframe(df_logs, use_container_width=True)
            st.caption(f"Showing {len(df_logs)} log entries")
        else:
            st.info("No audit logs available.")

# ============================================================================
# HELP
# ============================================================================

def page_help():
    """Help and user manual"""
    st.title("❓ Help & User Manual")

    tab1, tab2, tab3 = st.tabs(["Getting Started", "FAQ", "About"])

    with tab1:
        st.header("Getting Started")
        st.subheader("1. Create an Account")
        st.write("Go to the Login page → Register tab → fill in your details → click Register → then Login.")

        st.subheader("2. Create a Support Ticket")
        st.write("Go to Chat → click **New Ticket** → enter title, description, and priority → click **Create**.")

        st.subheader("3. Chat with an Agent")
        st.write(
            "Select your ticket → type your message in the chat box → click **Send Message**.\n\n"
            "The system automatically routes your message to the best agent:\n"
            "- **Technical** — software errors, bugs, crashes\n"
            "- **Billing** — payments, invoices, refunds\n"
            "- **HR** — benefits, leave, payroll\n"
            "- **Sales** — pricing, demos, purchases\n"
            "- **Security** — account security, fraud\n"
            "- **General** — everything else"
        )

        st.subheader("4. Ticket Lifecycle")
        st.write(
            "- 🟡 **Open** — just created, no messages yet\n"
            "- 🔵 **In Progress** — agent is working on it (set automatically on first message)\n"
            "- 🟢 **Resolved** — issue resolved\n"
            "- ⚫ **Closed** — ticket closed, no further messages allowed"
        )

    with tab2:
        st.header("Frequently Asked Questions")

        with st.expander("How are messages routed to agents?"):
            st.write("The system scans your message for keywords and routes to the matching specialist agent.")

        with st.expander("What LLM is being used?"):
            models_result = make_api_call("GET", "/api/ollama/models")
            if models_result and models_result.get("preferred"):
                st.write(f"Currently using Ollama model: **{models_result['preferred']}**")
            else:
                st.write("Ollama is not currently configured. Responses use a descriptive fallback. "
                         "To enable AI responses: install Ollama, run `ollama pull llama3`, and restart the backend.")

        with st.expander("Can I reopen a closed ticket?"):
            st.write("Closed tickets cannot be reopened. Create a new ticket and reference the old ticket ID.")

        with st.expander("How do I change a ticket's status?"):
            st.write("Use the **Close Ticket** button in the chat view. Admins can set any status via the API.")

    with tab3:
        st.header("About")
        st.write("""
        **Customer Support System v2.0**

        - **Backend**: FastAPI + SQLAlchemy + SQLite
        - **Frontend**: Streamlit
        - **LLM**: Ollama (local, runs any model you have installed)
        - **Agents**: Technical, Billing, HR, Sales, Security, General

        Agent responses are powered by whichever Ollama model is available locally.
        If Ollama is not running, a helpful fallback message is returned.
        """)

# ============================================================================
# GOVERNANCE
# ============================================================================

def page_governance():
    """Governance and compliance"""
    st.title("🏛️ Governance & Compliance")

    tab1, tab2 = st.tabs(["Audit Logs", "Policies"])

    with tab1:
        st.subheader("Audit Trail")
        logs_result = make_api_call("GET", "/api/analytics/audit-logs", params={"limit": 200})

        if logs_result and logs_result.get("logs"):
            df = pd.DataFrame(logs_result["logs"])

            col1, col2 = st.columns(2)
            with col1:
                action_filter = st.multiselect("Filter by Action", sorted(df["action"].unique().tolist()))
            with col2:
                resource_filter = st.multiselect("Filter by Resource", sorted(df["resource"].unique().tolist()))

            filtered = df.copy()
            if action_filter:
                filtered = filtered[filtered["action"].isin(action_filter)]
            if resource_filter:
                filtered = filtered[filtered["resource"].isin(resource_filter)]

            st.dataframe(filtered, use_container_width=True)

            col1, col2, col3 = st.columns(3)
            col1.metric("Total Log Entries", len(df))
            col2.metric("Filtered Entries", len(filtered))
            action_counts = df["action"].value_counts()
            col3.metric("Unique Actions", len(action_counts))

            if not df.empty:
                st.markdown("**Action Breakdown:**")
                fig = px.bar(
                    x=action_counts.index.tolist(),
                    y=action_counts.values.tolist(),
                    labels={"x": "Action", "y": "Count"},
                    title="Audit Log Actions"
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No audit logs yet.")

    with tab2:
        st.subheader("Governance Policies")
        st.info("""
        **Current Compliance Status:**
        - Audit Logging: ✅ Active — all actions logged with timestamp and user ID
        - Data Validation: ✅ Implemented — all inputs validated via Pydantic
        - Access Control: ✅ User-scoped ticket access
        - Password Security: ✅ Hashed storage
        """)
        st.write("""
        **Audit Policy:** All system actions (login, ticket creation, messages, updates) are
        recorded with user ID, timestamp, and details. Logs are retained indefinitely in SQLite.

        **Access Policy:** Users can only view and modify their own tickets. API endpoints
        require user_id for ticket operations.

        **Data Policy:** Passwords are stored as SHA-256 hashes. No plaintext credentials stored.
        """)

# ============================================================================
# MAIN
# ============================================================================

def main():
    if not check_api_health():
        st.error("⚠️ Backend API is not running! Start the backend: `python backend.py`")
        st.stop()

    with st.sidebar:
        st.title("🤖 Support System")
        st.markdown("---")

        if st.session_state.user_id:
            st.success(f"👤 **{st.session_state.username}**")
            page = st.radio(
                "Navigation",
                ["Dashboard", "Chat", "Analytics", "Governance", "Help"],
                label_visibility="collapsed"
            )
            st.markdown("---")
            if st.button("🚪 Logout", use_container_width=True):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()
        else:
            page = "Login"

    if page == "Login":
        page_login()
    elif page == "Dashboard":
        page_dashboard()
    elif page == "Chat":
        page_chat()
    elif page == "Analytics":
        page_analytics()
    elif page == "Governance":
        page_governance()
    elif page == "Help":
        page_help()


if __name__ == "__main__":
    main()
