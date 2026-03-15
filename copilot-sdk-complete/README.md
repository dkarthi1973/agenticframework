# 🤖 Copilot SDK Customer Support System

A complete, production-ready multi-agent customer support system built with **Copilot SDK**, **FastAPI**, and **Streamlit**.

## ✨ Features

- ✅ **Multi-Agent Orchestration** - 7 specialized agents (Technical, Billing, HR, Sales, Security, General, Router)
- ✅ **Intelligent Routing** - Automatic routing to appropriate agent based on issue type
- ✅ **Real-time Chat** - Interactive chat interface with AI agents
- ✅ **Ticket Management** - Create, track, and manage support tickets
- ✅ **Analytics Dashboard** - Real-time performance metrics and analytics
- ✅ **Governance & Compliance** - Complete audit logging and compliance tracking
- ✅ **User Management** - Registration, login, and user profiles
- ✅ **Help & Documentation** - Comprehensive user manual in the UI
- ✅ **Performance Monitoring** - Agent metrics and system health tracking

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  Streamlit Frontend                     │
│  (Chat, Tickets, Analytics, Governance, Help)          │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP/REST
┌────────────────────▼────────────────────────────────────┐
│                  FastAPI Backend                        │
│  (API Endpoints, Business Logic, Database)             │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│               Copilot SDK Agents                             │
│  (Router, Technical, Billing, HR, Sales, Security)     │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│              SQLite Database                            │
│  (Users, Tickets, Messages, Audit Logs, Metrics)       │
└─────────────────────────────────────────────────────────┘
```

## 📋 Prerequisites

- **Python 3.12+** (Download from https://www.python.org)
- **Windows 10/11** or any OS with Python support
- **Internet connection** (for LLM API calls)
- **Minimum 4GB RAM**

## 🚀 Quick Start

### Option 1: Automated Setup (Windows)

```bash
# Double-click run.bat
# Or from command prompt:
run.bat
```

This will:
1. Check Python installation
2. Install all dependencies
3. Start backend API (port 8003)
4. Start frontend (port 8501)

### Option 2: Manual Setup

**Step 1: Install Dependencies**
```bash
pip install -r requirements.txt
```

**Step 2: Start Backend (Terminal 1)**
```bash
python backend.py
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8003
```

**Step 3: Start Frontend (Terminal 2)**
```bash
streamlit run frontend.py
```

You should see:
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

## 🌐 Access the Application

- **Frontend UI**: http://localhost:8501
- **Backend API**: http://localhost:8003
- **API Documentation**: http://localhost:8003/docs
- **Alternative API Docs**: http://localhost:8003/redoc

## 📖 Usage Guide

### 1. Register & Login
- Click "Register" on the login page
- Enter username, email, password, and full name
- Click "Register" to create account
- Use credentials to login

### 2. Create a Support Ticket
- Go to "Chat" page
- Click "New Ticket" button
- Enter title and description
- Select priority level
- Click "Create Ticket"

### 3. Chat with Agents
- Your ticket is automatically routed to appropriate agent
- Type your message in chat box
- Click "Send Message"
- Agent responds based on issue type

### 4. View Analytics
- Go to "Analytics" page
- View agent performance metrics
- Monitor system health
- Check audit logs

### 5. Governance & Compliance
- Go to "Governance" page
- View audit logs of all actions
- Check compliance status
- Review governance policies

### 6. Help & Support
- Click "Help" page for user manual
- Find answers in FAQ section
- Troubleshooting guide for common issues
- Contact information for support

## 🗂️ Project Structure

```
copilot-sdk-complete/
├── backend.py              # FastAPI backend with agents
├── frontend.py             # Streamlit frontend UI
├── requirements.txt        # Python dependencies
├── .env                    # Configuration file
├── run.bat                 # Windows startup script
├── README.md               # This file
├── SETUP_GUIDE.md          # Detailed setup instructions
├── API_DOCUMENTATION.md    # API reference
└── HELP.md                 # User manual
```

## ⚙️ Configuration

Edit `.env` file to customize:

```env
# API Settings
API_PORT=8003
API_LOG_LEVEL=INFO

# Database
DATABASE_URL=sqlite:///./copilot-sdk_customer_support.db

# Copilot SDK Settings
CREWAI_VERBOSE=true
CREWAI_MEMORY=true

# Governance
GOVERNANCE_ENABLED=true
AUDIT_LOGGING=true

# Streamlit
STREAMLIT_SERVER_PORT=8501
```

## 🔌 API Endpoints

### Authentication
- `POST /api/users/register` - Register new user
- `POST /api/users/login` - User login

### Tickets
- `POST /api/tickets` - Create ticket
- `GET /api/tickets/{ticket_id}` - Get ticket details

### Messages
- `POST /api/messages` - Send message
- `POST /api/chat` - Chat with agent

### Analytics
- `GET /api/analytics/agents` - Agent metrics
- `GET /api/analytics/audit-logs` - Audit logs
- `GET /api/system/status` - System status

## 🤖 Agents

| Agent | Role | Handles |
| :--- | :--- | :--- |
| **Technical** | Technical Support | Software issues, errors, bugs |
| **Billing** | Billing Support | Payments, invoices, subscriptions |
| **HR** | HR Support | Benefits, leave, employment |
| **Sales** | Sales Support | Product info, pricing, demos |
| **Security** | Security Specialist | Account security, fraud |
| **General** | General Support | General inquiries, information |
| **Router** | Support Router | Routes to appropriate agent |

## 📊 Database Schema

### Tables
- **users** - User accounts and authentication
- **tickets** - Support tickets
- **messages** - Chat messages
- **audit_logs** - Action audit trail
- **agent_metrics** - Agent performance metrics

## 🔐 Security Features

- ✅ User authentication with password hashing
- ✅ Complete audit logging
- ✅ Compliance policy tracking
- ✅ CORS protection
- ✅ Input validation with Pydantic
- ✅ SQL injection prevention

## 🐛 Troubleshooting

### Backend won't start
- Check if port 8003 is in use: `netstat -ano | findstr :8003`
- Kill process: `taskkill /PID <PID> /F`
- Or change port in `.env`

### Frontend won't connect to backend
- Verify backend is running on port 8003
- Check firewall settings
- Clear browser cache
- Try http://localhost:8003/health

### Database errors
- Delete `copilot-sdk_customer_support.db` to reset
- Check file permissions
- Ensure write access to directory

### Dependencies installation fails
- Upgrade pip: `python -m pip install --upgrade pip`
- Try: `pip install -r requirements.txt --upgrade`
- Check Python version: `python --version`

## 📚 Additional Documentation

- `SETUP_GUIDE.md` - Detailed setup instructions
- `API_DOCUMENTATION.md` - Complete API reference
- `HELP.md` - User manual and FAQs

## 🤝 Support

For issues or questions:
- Check the Help page in the application
- Review troubleshooting section
- Check API documentation
- Contact: support@copilot-sdk-support.com

## 📝 License

This project is provided as-is for educational and commercial use.

## 🎯 Next Steps

1. ✅ Start the application using `run.bat`
2. ✅ Register a new account
3. ✅ Create a support ticket
4. ✅ Chat with an AI agent
5. ✅ View analytics and metrics
6. ✅ Explore governance features

---

**Happy supporting with Copilot SDK!** 🚀

**Version:** 1.0.0  
**Framework:** Copilot SDK  
**Backend:** FastAPI  
**Frontend:** Streamlit  
**Database:** SQLite  
**Last Updated:** 2024
