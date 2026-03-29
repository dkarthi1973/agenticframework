# 🤖 Complete Agentic AI Frameworks - Customer Support System

This package contains **FOUR COMPLETE, INDEPENDENT** implementations of a multi-agent customer support system using different agentic AI frameworks.

## 📦 What's Inside

Each framework is a **completely standalone project** with its own:
- ✅ Backend (FastAPI)
- ✅ Frontend (Streamlit)
- ✅ Database (SQLite)
- ✅ Configuration (.env)
- ✅ Dependencies (requirements.txt)
- ✅ Documentation (README, SETUP_GUIDE, API_DOCUMENTATION)
- ✅ Run scripts (run.bat for Windows)

---

## 🚀 Four Frameworks

### 1. 🤖 CrewAI (Port 8000)
**Hierarchical multi-agent orchestration**

```bash
cd crewai-complete
run.bat
# Or: python backend.py (Terminal 1) & streamlit run frontend.py (Terminal 2)
```

**Features:**
- Role-based agent definitions with backstories
- Hierarchical delegation and collaboration
- Manager agent for coordination
- Automatic agent selection

**Access:**
- Frontend: http://localhost:8501
- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

### 2. 📊 LangGraph (Port 8001)
**State-graph based workflow orchestration**

```bash
cd langgraph-complete
run.bat
# Or: python backend.py (Terminal 1) & streamlit run frontend.py (Terminal 2)
```

**Features:**
- Explicit state management with TypedDict
- State graph nodes for each agent
- Conditional routing with precise control
- State transitions and workflows

**Access:**
- Frontend: http://localhost:8501
- Backend: http://localhost:8001
- API Docs: http://localhost:8001/docs

---

### 3 🧠 Claude SDK (Port 8002)
**Direct Anthropic API integration with custom tools**

```bash
cd claude-sdk-complete
run.bat
# Or: python backend.py (Terminal 1) & streamlit run frontend.py (Terminal 2)
```

**Features:**
- Direct Claude API integration
- Custom tool-based routing
- Maximum flexibility and control
- Tool execution and chaining

**Access:**
- Frontend: http://localhost:8501
- Backend: http://localhost:8002
- API Docs: http://localhost:8002/docs

---

### 4. 🔮 Copilot SDK (Port 8003)
**GitHub Copilot SDK with agent factory pattern**

```bash
cd copilot-sdk-complete
run.bat
# Or: python backend.py (Terminal 1) & streamlit run frontend.py (Terminal 2)
```

**Features:**
- GitHub Copilot SDK integration
- Agent factory pattern
- Dynamic agent creation
- Permission-based access control

**Access:**
- Frontend: http://localhost:8501
- Backend: http://localhost:8003
- API Docs: http://localhost:8003/docs

---

## 📋 Project Structure

```
complete-frameworks/
│
├── crewai-complete/
│   ├── backend.py              # CrewAI backend
│   ├── frontend.py             # Streamlit UI
│   ├── requirements.txt        # Dependencies
│   ├── .env                    # Configuration
│   ├── run.bat                 # Windows startup
│   ├── README.md               # Project overview
│   ├── SETUP_GUIDE.md          # Setup instructions
│   └── API_DOCUMENTATION.md    # API reference
│
├── langgraph-complete/
│   ├── backend.py              # LangGraph backend
│   ├── frontend.py             # Streamlit UI
│   ├── requirements.txt        # Dependencies
│   ├── .env                    # Configuration
│   ├── run.bat                 # Windows startup
│   ├── README.md               # Project overview
│   ├── SETUP_GUIDE.md          # Setup instructions
│   └── API_DOCUMENTATION.md    # API reference
│
├── claude-sdk-complete/
│   ├── backend.py              # Claude SDK backend
│   ├── frontend.py             # Streamlit UI
│   ├── requirements.txt        # Dependencies
│   ├── .env                    # Configuration
│   ├── run.bat                 # Windows startup
│   ├── README.md               # Project overview
│   ├── SETUP_GUIDE.md          # Setup instructions
│   └── API_DOCUMENTATION.md    # API reference
│
├── copilot-sdk-complete/
│   ├── backend.py              # Copilot SDK backend
│   ├── frontend.py             # Streamlit UI
│   ├── requirements.txt        # Dependencies
│   ├── .env                    # Configuration
│   ├── run.bat                 # Windows startup
│   ├── README.md               # Project overview
│   ├── SETUP_GUIDE.md          # Setup instructions
│   └── API_DOCUMENTATION.md    # API reference
│
└── README.md                   # This file
```

---

## ✨ Features (All Frameworks)

### Core Features
- ✅ Multi-agent orchestration (7 specialized agents)
- ✅ Intelligent routing based on issue type
- ✅ Real-time chat with AI agents
- ✅ Support ticket management
- ✅ User registration and authentication
- ✅ Chat history and message persistence

### Analytics & Monitoring
- ✅ Agent performance metrics
- ✅ System health monitoring
- ✅ Response time tracking
- ✅ Success rate calculation
- ✅ Real-time dashboards

### Governance & Compliance
- ✅ Complete audit logging
- ✅ Compliance policy tracking
- ✅ Performance monitoring
- ✅ Approval workflows
- ✅ Risk assessment

### User Interface
- ✅ Streamlit-based UI
- ✅ Chat interface
- ✅ Ticket management
- ✅ Analytics dashboard
- ✅ Governance dashboard
- ✅ Comprehensive help page

---

## 🎯 Agents (All Frameworks)

Each framework includes 7 specialized agents:

| Agent | Role | Handles |
| :--- | :--- | :--- |
| **Technical** | Technical Support | Software issues, errors, bugs |
| **Billing** | Billing Support | Payments, invoices, subscriptions |
| **HR** | HR Support | Benefits, leave, employment |
| **Sales** | Sales Support | Product info, pricing, demos |
| **Security** | Security Specialist | Account security, fraud |
| **General** | General Support | General inquiries, information |
| **Router** | Support Router | Routes to appropriate agent |

---

## 🚀 Quick Start

### Option 1: Run All Frameworks Simultaneously

**Terminal 1 - CrewAI:**
```bash
cd crewai-complete && python backend.py
```

**Terminal 2 - CrewAI Frontend:**
```bash
cd crewai-complete && streamlit run frontend.py
```

**Terminal 3 - LangGraph:**
```bash
cd langgraph-complete && python backend.py
```

**Terminal 4 - LangGraph Frontend:**
```bash
cd langgraph-complete && streamlit run frontend.py
```

*(Repeat for Claude SDK and Copilot SDK on different ports)*

### Option 2: Run One Framework at a Time

```bash
cd crewai-complete
run.bat  # Starts both backend and frontend
```

### Option 3: Manual Setup

**Step 1: Install Dependencies**
```bash
cd crewai-complete
pip install -r requirements.txt
```

**Step 2: Start Backend**
```bash
python backend.py
```

**Step 3: Start Frontend (New Terminal)**
```bash
streamlit run frontend.py
```

---

## 🌐 Access Points

### CrewAI (Port 8000)
- Frontend: http://localhost:8501
- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs

### LangGraph (Port 8001)
- Frontend: http://localhost:8501
- Backend: http://localhost:8001
- API Docs: http://localhost:8001/docs

### Claude SDK (Port 8002)
- Frontend: http://localhost:8501
- Backend: http://localhost:8002
- API Docs: http://localhost:8002/docs

### Copilot SDK (Port 8003)
- Frontend: http://localhost:8501
- Backend: http://localhost:8003
- API Docs: http://localhost:8003/docs

---

## 📚 Documentation

Each framework includes comprehensive documentation:

- **README.md** - Project overview and features
- **SETUP_GUIDE.md** - Step-by-step installation (20+ pages)
- **API_DOCUMENTATION.md** - Complete API reference

---

## 🔧 System Requirements

- **Python**: 3.12+
- **OS**: Windows 10/11, macOS, or Linux
- **RAM**: 4 GB minimum (8 GB recommended)
- **Disk Space**: 500 MB per framework
- **Internet**: Required for LLM API calls

---

## 📋 First Run Checklist

- [ ] Extract all files
- [ ] Choose a framework
- [ ] Read SETUP_GUIDE.md
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Start backend: `python backend.py`
- [ ] Start frontend: `streamlit run frontend.py`
- [ ] Register account
- [ ] Create support ticket
- [ ] Chat with agent
- [ ] View analytics
- [ ] Explore help page

---

## 🔄 Switching Between Frameworks

To switch from one framework to another:

1. Stop current backend and frontend (Ctrl+C)
2. Navigate to different framework folder
3. Start new backend and frontend
4. Frontend will automatically connect to new backend port

---

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Find process using port
netstat -ano | findstr :8000

# Kill process
taskkill /PID <PID> /F
```

### Dependencies Not Installing
```bash
# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt --upgrade
```

### Backend Not Responding
1. Check if backend is running on correct port
2. Verify firewall settings
3. Check backend logs for errors
4. Restart backend service

### Frontend Can't Connect
1. Verify backend is running
2. Check correct port in frontend code
3. Clear browser cache
4. Try different browser

---

## 📊 Comparison

| Feature | CrewAI | LangGraph | Claude SDK | Copilot SDK |
| :--- | :--- | :--- | :--- | :--- |
| **Orchestration** | Hierarchical | State-Graph | Tool-Based | Factory Pattern |
| **Complexity** | Medium | Medium | Low | High |
| **Flexibility** | Medium | High | Very High | High |
| **Learning Curve** | Medium | Medium | Low | High |
| **Best For** | Teams | Workflows | Simplicity | Enterprise |

---

## 🎓 Learning Path

1. **Start with Claude SDK** - Simplest to understand
2. **Move to CrewAI** - Learn hierarchical orchestration
3. **Explore LangGraph** - Understand state management
4. **Master Copilot SDK** - Advanced patterns

---

## 📞 Support

For each framework:
1. Read the included documentation
2. Check the Help page in the UI
3. Review API documentation
4. Check backend logs

---

## 🎉 Next Steps

1. ✅ Choose a framework
2. ✅ Navigate to its folder
3. ✅ Read SETUP_GUIDE.md
4. ✅ Run the application
5. ✅ Test all features
6. ✅ Compare frameworks
7. ✅ Customize for your needs

---

## 📝 File Summary

**Total Files**: 28 files  
**Total Size**: ~2 MB (uncompressed)  
**Backend Code**: ~2,000 lines  
**Frontend Code**: ~1,500 lines  
**Documentation**: ~100 KB  

---

## ✅ Verification

To verify all frameworks are set up correctly:

```bash
# Check CrewAI
cd crewai-complete && python -c "import crewai; print('✓ CrewAI OK')"

# Check LangGraph
cd ../langgraph-complete && python -c "import langgraph; print('✓ LangGraph OK')"

# Check Claude SDK
cd ../claude-sdk-complete && python -c "import anthropic; print('✓ Claude SDK OK')"

# Check Copilot SDK
cd ../copilot-sdk-complete && python -c "import copilot; print('✓ Copilot SDK OK')"
```

---

## 🚀 Deployment

Each framework can be deployed independently:

1. **Local**: Run directly on Windows/Mac/Linux
2. **Docker**: Containerize each framework
3. **Cloud**: Deploy to AWS, Azure, GCP
4. **Server**: Run on dedicated server

---

**Happy exploring with agentic AI frameworks!** 🎉

**Version**: 1.0.0  
**Last Updated**: 2024  
**Status**: Production Ready
