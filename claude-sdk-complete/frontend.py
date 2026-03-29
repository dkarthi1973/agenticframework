"""
CrewAI Customer Support System - Complete Frontend
Streamlit UI with chat, tickets, analytics, help, and governance
"""

import streamlit as st
import requests
import json
from datetime import datetime
from typing import Optional
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

# ============================================================================
# CONFIGURATION
# ============================================================================

API_BASE_URL = "http://localhost:8002"
st.set_page_config(
    page_title="CrewAI Support System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# SESSION STATE
# ============================================================================

if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "username" not in st.session_state:
    st.session_state.username = None
if "current_ticket" not in st.session_state:
    st.session_state.current_ticket = None
if "messages" not in st.session_state:
    st.session_state.messages = []

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def make_api_call(method: str, endpoint: str, data: dict = None, params: dict = None):
    """Make API call to backend"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if method == "GET":
            response = requests.get(url, params=params, headers=headers)
        elif method == "POST":
            response = requests.post(url, json=data, headers=headers)
        elif method == "PUT":
            response = requests.put(url, json=data, headers=headers)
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
    """Check if API is running"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

# ============================================================================
# AUTHENTICATION PAGES
# ============================================================================

def page_login():
    """Login page"""
    st.title("🔐 CrewAI Customer Support - Login")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("---")
        
        tab1, tab2 = st.tabs(["Login", "Register"])
        
        with tab1:
            st.subheader("Login to Your Account")
            
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            
            if st.button("Login", use_container_width=True, type="primary"):
                if username and password:
                    result = make_api_call("POST", "/api/login", {
                        "email": username,
                        "password": password
                    })
                    
                    if result:
                        st.session_state.user_id = result["id"]
                        st.session_state.username = result["username"]
                        st.success(f"Welcome back, {result['username']}!")
                        st.rerun()
                else:
                    st.warning("Please enter both username and password")
        
        with tab2:
            st.subheader("Create New Account")
            
            reg_username = st.text_input("Username", key="reg_username")
            reg_email = st.text_input("Email", key="reg_email")
            reg_password = st.text_input("Password", type="password", key="reg_password")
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
                        st.success("Account created successfully! Please login.")
                else:
                    st.warning("Please fill in all fields")

# ============================================================================
# MAIN APPLICATION PAGES
# ============================================================================

def page_dashboard():
    """Dashboard page"""
    st.title("📊 Dashboard")

    # System Status
    status_result = make_api_call("GET", "/api/analytics/dashboard")

    if status_result:
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Total Users", status_result["total_users"])
        with col2:
            st.metric("Total Tickets", status_result["total_tickets"])
        with col3:
            st.metric("Open Tickets", status_result["open_tickets"])
        with col4:
            st.metric("Closed Tickets", status_result["closed_tickets"])

    st.markdown("---")

    # Agent Metrics
    st.subheader("Agent Performance Metrics")

    metrics_result = make_api_call("GET", "/api/analytics/agents")

    if metrics_result:
        df = pd.DataFrame(metrics_result)

        col1, col2 = st.columns(2)

        with col1:
            st.dataframe(df, use_container_width=True)

        with col2:
            if not df.empty:
                fig = px.bar(df, x="agent_name", y="total_interactions",
                            title="Agent Interactions")
                st.plotly_chart(fig, use_container_width=True)

def page_chat():
    """Chat page"""
    st.title("💬 Chat with Support Agents")
    
    col1, col2 = st.columns([1, 3])
    
    with col1:
        st.subheader("Tickets")
        
        # Create new ticket
        if st.button("➕ New Ticket", use_container_width=True):
            st.session_state.show_new_ticket = True
        
        if st.session_state.get("show_new_ticket", False):
            with st.form("new_ticket_form"):
                title = st.text_input("Ticket Title")
                description = st.text_area("Description")
                priority = st.selectbox("Priority", ["low", "medium", "high", "critical"])
                
                if st.form_submit_button("Create Ticket"):
                    result = make_api_call("POST", "/api/tickets", {
                        "title": title,
                        "description": description,
                        "priority": priority
                    }, {"user_id": st.session_state.user_id})
                    
                    if result:
                        st.session_state.current_ticket = result["id"]
                        st.session_state.show_new_ticket = False
                        st.success("Ticket created!")
                        st.rerun()
    
    with col2:
        if st.session_state.current_ticket:
            st.subheader(f"Ticket #{st.session_state.current_ticket}")
            
            # Get ticket details
            ticket = make_api_call("GET", f"/api/tickets/{st.session_state.current_ticket}")
            
            if ticket:
                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("Status", ticket["status"])
                with col_b:
                    st.metric("Priority", ticket["priority"])
                with col_c:
                    st.metric("Agent", ticket.get("assigned_agent", "Unassigned"))
                
                st.markdown("---")
                
                # Chat interface
                st.subheader("Chat")
                
                user_message = st.text_area("Your message:", height=100)
                
                if st.button("Send Message", use_container_width=True, type="primary"):
                    if user_message:
                        result = make_api_call("POST", "/api/chat", {
                            "ticket_id": st.session_state.current_ticket,
                            "message": user_message
                        }, {"user_id": st.session_state.user_id})
                        
                        if result:
                            st.success("Message sent!")
                            st.info(f"**Agent Response:** {result['agent_response']}")
        else:
            st.info("Select or create a ticket to start chatting")

def page_analytics():
    """Analytics page"""
    st.title("📈 Analytics & Monitoring")
    
    tab1, tab2, tab3 = st.tabs(["Agent Performance", "System Metrics", "Audit Logs"])
    
    with tab1:
        st.subheader("Agent Performance")

        metrics_result = make_api_call("GET", "/api/analytics/agents")

        if metrics_result:
            df = pd.DataFrame(metrics_result)

            col1, col2 = st.columns(2)

            with col1:
                fig1 = px.bar(df, x="agent_name", y="resolved_tickets",
                             title="Resolved Tickets by Agent")
                st.plotly_chart(fig1, use_container_width=True)

            with col2:
                fig2 = px.line(df, x="agent_name", y="avg_response_time",
                              title="Average Response Time by Agent")
                st.plotly_chart(fig2, use_container_width=True)

            st.dataframe(df, use_container_width=True)

    with tab2:
        st.subheader("System Metrics")

        status_result = make_api_call("GET", "/api/analytics/dashboard")

        if status_result:
            col1, col2 = st.columns(2)

            with col1:
                st.metric("Total Users", status_result["total_users"])
                st.metric("Total Tickets", status_result["total_tickets"])

            with col2:
                st.metric("Open Tickets", status_result["open_tickets"])
                st.metric("Closed Tickets", status_result["closed_tickets"])

    with tab3:
        st.subheader("Audit Logs")

        logs_result = make_api_call("GET", "/api/audit-logs", params={"limit": 50})

        if logs_result:
            df_logs = pd.DataFrame(logs_result)
            st.dataframe(df_logs, use_container_width=True)

def page_help():
    """Help and user manual page"""
    st.title("❓ Help & User Manual")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Getting Started", "Features", "FAQ", "Troubleshooting", "Contact"])
    
    with tab1:
        st.header("Getting Started")
        
        st.subheader("1. Create an Account")
        st.write("""
        - Click on the **Register** tab on the login page
        - Enter your username, email, password, and full name
        - Click **Register** to create your account
        - Use your credentials to login
        """)
        
        st.subheader("2. Create a Support Ticket")
        st.write("""
        - Go to the **Chat** page
        - Click **New Ticket** button
        - Enter a title and detailed description of your issue
        - Select priority level (low, medium, high, critical)
        - Click **Create Ticket**
        """)
        
        st.subheader("3. Chat with Support Agents")
        st.write("""
        - Your ticket will be automatically routed to the appropriate agent
        - Type your message in the chat box
        - Click **Send Message**
        - The AI agent will respond based on your issue type
        """)
    
    with tab2:
        st.header("Features")
        
        st.subheader("🤖 Multi-Agent Support")
        st.write("""
        Our system uses CrewAI to provide specialized support agents:
        - **Technical Support**: Software and technical issues
        - **Billing Support**: Payment and invoice questions
        - **HR Support**: Employee benefits and HR inquiries
        - **Sales Support**: Product information and pricing
        - **Security Support**: Account security and fraud prevention
        - **General Support**: General inquiries and information
        """)
        
        st.subheader("📊 Analytics Dashboard")
        st.write("""
        Track agent performance and system metrics:
        - View agent success rates and response times
        - Monitor system health and activity
        - Access audit logs for compliance
        """)
        
        st.subheader("🔐 Governance & Compliance")
        st.write("""
        Enterprise-grade governance features:
        - Complete audit logging of all actions
        - Compliance policy tracking
        - Performance monitoring and alerts
        - Approval workflows for sensitive operations
        """)
    
    with tab3:
        st.header("Frequently Asked Questions")
        
        with st.expander("How do I create a ticket?"):
            st.write("Go to Chat page → Click 'New Ticket' → Fill in details → Click 'Create Ticket'")
        
        with st.expander("How are my tickets routed?"):
            st.write("Our AI system analyzes your issue and routes it to the most appropriate agent based on keywords and content.")
        
        with st.expander("What if I'm not satisfied with the response?"):
            st.write("You can continue the conversation in the same ticket. The system will escalate if needed.")
        
        with st.expander("How long does it take to get a response?"):
            st.write("Most issues are addressed within minutes. Complex issues may take longer.")
        
        with st.expander("Can I see my ticket history?"):
            st.write("Yes, all your tickets and messages are saved in your account for future reference.")
        
        with st.expander("Is my information secure?"):
            st.write("Yes, all data is encrypted and stored securely. We comply with data protection regulations.")
        
        with st.expander("Can I reopen a closed ticket?"):
            st.write("You can create a new ticket with a reference to the previous one.")
        
        with st.expander("How do I provide feedback?"):
            st.write("After each interaction, you can rate the agent and provide feedback through the system.")
    
    with tab4:
        st.header("Troubleshooting")
        
        st.subheader("❌ Can't Login")
        st.write("""
        - Verify your username and password are correct
        - Check if your account is active
        - Try resetting your password
        - Contact support if the issue persists
        """)
        
        st.subheader("❌ Can't Create a Ticket")
        st.write("""
        - Ensure you are logged in
        - Check that you have filled in all required fields
        - Verify your internet connection
        - Try refreshing the page
        """)
        
        st.subheader("❌ No Response from Agent")
        st.write("""
        - Check your internet connection
        - Verify the API backend is running on port 8002
        - Check the browser console for errors
        - Try creating a new ticket
        """)
        
        st.subheader("❌ Slow Response Times")
        st.write("""
        - Check your internet connection speed
        - Close other applications using bandwidth
        - Try accessing during off-peak hours
        - Clear your browser cache
        """)
        
        st.subheader("❌ Database Connection Error")
        st.write("""
        - Ensure the backend is running
        - Check that SQLite database file exists
        - Verify database permissions
        - Restart the backend service
        """)
    
    with tab5:
        st.header("Contact Support")
        
        st.subheader("📧 Email Support")
        st.write("support@crewai-support.com")
        
        st.subheader("📞 Phone Support")
        st.write("+1-800-SUPPORT")
        
        st.subheader("💬 Live Chat")
        st.write("Available Monday-Friday, 9 AM - 6 PM EST")
        
        st.subheader("🐛 Report a Bug")
        st.write("Found an issue? Report it at: bugs@crewai-support.com")
        
        st.subheader("💡 Feature Request")
        st.write("Have an idea? Share it at: features@crewai-support.com")
        
        st.markdown("---")
        
        st.subheader("About CrewAI Support System")
        st.write("""
        **Version:** 1.0.0  
        **Framework:** CrewAI  
        **Backend:** FastAPI  
        **Frontend:** Streamlit  
        **Database:** SQLite  
        
        This is a multi-agent customer support system powered by CrewAI,
        providing intelligent routing and specialized support for various domains.
        """)

def page_governance():
    """Governance and compliance page"""
    st.title("🏛️ Governance & Compliance")
    
    tab1, tab2, tab3 = st.tabs(["Audit Logs", "Compliance", "Policies"])
    
    with tab1:
        st.subheader("Audit Logs")
        
        logs_result = make_api_call("GET", "/api/audit-logs", params={"limit": 100})

        if logs_result:
            df_logs = pd.DataFrame(logs_result)
            
            # Filters
            col1, col2 = st.columns(2)
            
            with col1:
                action_filter = st.multiselect("Filter by Action", 
                                              df_logs["action"].unique())
            
            with col2:
                status_filter = st.multiselect("Filter by Status",
                                              df_logs["status"].unique())
            
            # Apply filters
            filtered_df = df_logs
            if action_filter:
                filtered_df = filtered_df[filtered_df["action"].isin(action_filter)]
            if status_filter:
                filtered_df = filtered_df[filtered_df["status"].isin(status_filter)]
            
            st.dataframe(filtered_df, use_container_width=True)
            
            # Statistics
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total Actions", len(df_logs))
            with col2:
                success_count = len(df_logs[df_logs["status"] == "success"])
                st.metric("Successful", success_count)
            with col3:
                failure_count = len(df_logs[df_logs["status"] == "failure"])
                st.metric("Failed", failure_count)
    
    with tab2:
        st.subheader("Compliance Status")
        
        st.info("""
        **Compliance Framework:**
        - Data Protection: ✅ Compliant
        - Access Control: ✅ Implemented
        - Audit Logging: ✅ Active
        - Encryption: ✅ Enabled
        - Backup: ✅ Configured
        """)
    
    with tab3:
        st.subheader("Governance Policies")
        
        st.write("""
        **1. Data Protection Policy**
        - All user data is encrypted at rest and in transit
        - Access is restricted to authorized personnel
        - Regular backups are maintained
        
        **2. Access Control Policy**
        - Role-based access control (RBAC)
        - Multi-factor authentication available
        - Session timeout after 30 minutes of inactivity
        
        **3. Audit Policy**
        - All actions are logged with timestamp and user ID
        - Audit logs are retained for 1 year
        - Regular audit reviews are conducted
        
        **4. Incident Response Policy**
        - Security incidents are reported within 24 hours
        - Root cause analysis is performed
        - Corrective actions are implemented
        """)

# ============================================================================
# MAIN APPLICATION
# ============================================================================

def main():
    """Main application"""
    
    # Check API health
    if not check_api_health():
        st.error("⚠️ Backend API is not running! Please start the backend on port 8002.")
        st.stop()
    
    # Sidebar
    with st.sidebar:
        st.title("🤖 CrewAI Support")
        st.markdown("---")
        
        if st.session_state.user_id:
            st.success(f"Logged in as: **{st.session_state.username}**")
            
            page = st.radio(
                "Navigation",
                ["Dashboard", "Chat", "Analytics", "Governance", "Help"],
                label_visibility="collapsed"
            )
            
            st.markdown("---")
            
            if st.button("🚪 Logout", use_container_width=True):
                st.session_state.user_id = None
                st.session_state.username = None
                st.rerun()
        else:
            page = "Login"
    
    # Main content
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
