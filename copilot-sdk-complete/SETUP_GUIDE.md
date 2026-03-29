# 📖 Copilot SDK Customer Support System - Setup Guide

Complete step-by-step guide to install and run the Copilot SDK customer support system.

## 📋 Table of Contents

1. [System Requirements](#system-requirements)
2. [Pre-Installation Checklist](#pre-installation-checklist)
3. [Installation Steps](#installation-steps)
4. [Running the Application](#running-the-application)
5. [Verification](#verification)
6. [Troubleshooting](#troubleshooting)
7. [First Run Guide](#first-run-guide)

---

## 🖥️ System Requirements

### Minimum Requirements
- **OS**: Windows 10/11, macOS, or Linux
- **Python**: 3.12 or higher
- **RAM**: 4 GB minimum
- **Disk Space**: 500 MB
- **Internet**: Required for LLM API calls

### Recommended Requirements
- **OS**: Windows 11 or latest macOS/Linux
- **Python**: 3.12 (latest stable)
- **RAM**: 8 GB or more
- **Disk Space**: 2 GB
- **Internet**: High-speed connection

---

## ✅ Pre-Installation Checklist

### Step 1: Verify Python Installation

**Windows:**
```bash
python --version
```

**macOS/Linux:**
```bash
python3 --version
```

Expected output: `Python 3.12.x` or higher

If not installed, download from: https://www.python.org/downloads/

### Step 2: Verify pip Installation

```bash
pip --version
```

Expected output: `pip 23.x.x from ...`

### Step 3: Check Internet Connection

```bash
ping google.com
```

Should show successful responses.

### Step 4: Verify Ports are Available

**Windows:**
```bash
netstat -ano | findstr :8003
netstat -ano | findstr :8501
```

If ports are in use, you'll see a PID. Kill the process:
```bash
taskkill /PID <PID> /F
```

---

## 🔧 Installation Steps

### Step 1: Extract Project Files

1. Download `copilot-sdk-complete.zip`
2. Extract to your desired location
3. Navigate to the extracted folder:
   ```bash
   cd copilot-sdk-complete
   ```

### Step 2: Create Python Virtual Environment (Optional but Recommended)

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

### Step 3: Upgrade pip

```bash
python -m pip install --upgrade pip
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- Copilot SDK
- FastAPI
- Streamlit
- SQLAlchemy
- Pydantic
- And all other required packages

**Installation time**: 3-5 minutes depending on internet speed

### Step 5: Verify Installation

```bash
python -c "import copilot-sdk; import fastapi; import streamlit; print('✓ All dependencies installed successfully')"
```

---

## 🚀 Running the Application

### Method 1: Automated Script (Windows Only)

Double-click `run.bat` or run:
```bash
run.bat
```

This will automatically:
1. Check dependencies
2. Start backend (port 8003)
3. Start frontend (port 8501)
4. Open browser windows

### Method 2: Manual Startup

**Terminal 1 - Start Backend:**
```bash
python backend.py
```

Wait for message:
```
INFO:     Uvicorn running on http://0.0.0.0:8003
```

**Terminal 2 - Start Frontend:**
```bash
streamlit run frontend.py
```

Wait for message:
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

### Method 3: Using Uvicorn Directly

**Terminal 1:**
```bash
uvicorn backend:app --host 0.0.0.0 --port 8003 --reload
```

**Terminal 2:**
```bash
streamlit run frontend.py --server.port 8501
```

---

## ✅ Verification

### Check Backend Health

Open browser and visit:
```
http://localhost:8003/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2024-03-15T10:30:00.123456",
  "service": "copilot-sdk-customer-support"
}
```

### Check API Documentation

Visit:
```
http://localhost:8003/docs
```

You should see interactive API documentation with all endpoints.

### Check Frontend

Visit:
```
http://localhost:8501
```

You should see the Streamlit login page.

### Check Database

Verify database file exists:
```bash
ls -la copilot-sdk_customer_support.db
```

Or on Windows:
```bash
dir copilot-sdk_customer_support.db
```

---

## 🐛 Troubleshooting

### Issue: "Python is not recognized"

**Solution:**
1. Verify Python is installed: https://www.python.org
2. Add Python to PATH:
   - Windows: During installation, check "Add Python to PATH"
   - Or manually add: `C:\Users\YourUsername\AppData\Local\Programs\Python\Python312`
3. Restart terminal and try again

### Issue: "ModuleNotFoundError: No module named 'copilot-sdk'"

**Solution:**
```bash
pip install copilot-sdk==0.1.32
pip install -r requirements.txt
```

### Issue: "Port 8003 already in use"

**Solution:**
```bash
# Find process using port 8003
netstat -ano | findstr :8003

# Kill the process (replace PID with actual number)
taskkill /PID 1234 /F

# Or change port in .env
API_PORT=8003
```

### Issue: "Address already in use" for Streamlit

**Solution:**
```bash
# Kill process using port 8501
netstat -ano | findstr :8501
taskkill /PID 1234 /F

# Or run on different port
streamlit run frontend.py --server.port 8502
```

### Issue: "Backend not responding"

**Solution:**
1. Verify backend is running: `http://localhost:8003/health`
2. Check for errors in backend terminal
3. Restart backend: Stop and run `python backend.py` again
4. Check firewall settings

### Issue: "Database locked"

**Solution:**
```bash
# Delete database to reset
rm copilot-sdk_customer_support.db

# Or on Windows
del copilot-sdk_customer_support.db

# Restart backend to recreate
python backend.py
```

### Issue: "Permission denied" on database

**Solution:**
1. Check file permissions
2. Run terminal as Administrator (Windows)
3. Or move project to different directory with write access

### Issue: "SSL Certificate Error"

**Solution:**
1. Update certificates: `pip install --upgrade certifi`
2. Or disable SSL verification (not recommended for production):
   ```python
   import ssl
   ssl._create_default_https_context = ssl._create_unverified_context
   ```

---

## 🎯 First Run Guide

### Step 1: Start Application

```bash
run.bat  # Windows
# or manually start backend and frontend
```

### Step 2: Register Account

1. Open http://localhost:8501
2. Click "Register" tab
3. Enter:
   - Username: `testuser`
   - Email: `test@example.com`
   - Password: `password123`
   - Full Name: `Test User`
4. Click "Register"

### Step 3: Login

1. Click "Login" tab
2. Enter credentials:
   - Username: `testuser`
   - Password: `password123`
3. Click "Login"

### Step 4: Create Support Ticket

1. Go to "Chat" page
2. Click "New Ticket" button
3. Enter:
   - Title: `Test Technical Issue`
   - Description: `I'm having trouble with the software installation`
   - Priority: `medium`
4. Click "Create Ticket"

### Step 5: Chat with Agent

1. Type message: `Can you help me with installation?`
2. Click "Send Message"
3. Wait for agent response

### Step 6: View Analytics

1. Go to "Analytics" page
2. View agent performance metrics
3. Check system status

### Step 7: Explore Help

1. Go to "Help" page
2. Read user manual
3. Check FAQ section
4. Review troubleshooting guide

---

## 📊 Configuration

### Edit .env File

Open `.env` in text editor and customize:

```env
# Change API port
API_PORT=8003

# Change database location
DATABASE_URL=sqlite:///./my_database.db

# Enable/disable features
GOVERNANCE_ENABLED=true
AUDIT_LOGGING=true

# Change log level
LOG_LEVEL=DEBUG
```

Restart backend for changes to take effect.

---

## 🔄 Updating Dependencies

To update all packages to latest versions:

```bash
pip install --upgrade -r requirements.txt
```

To update specific package:

```bash
pip install --upgrade copilot-sdk
```

---

## 📝 Logs and Debugging

### View Backend Logs

Logs are displayed in terminal where backend is running.

### Enable Debug Mode

Edit `.env`:
```env
DEBUG_MODE=true
LOG_LEVEL=DEBUG
```

Restart backend.

### View Database

To inspect database:

```bash
# Using SQLite CLI
sqlite3 copilot-sdk_customer_support.db

# View tables
.tables

# Query data
SELECT * FROM users;
```

---

## 🔐 Security Setup

### Change Secret Key

Edit `.env`:
```env
SECRET_KEY=your-new-secret-key-here
```

### Enable HTTPS (Production)

1. Generate SSL certificate
2. Update FastAPI configuration
3. Update frontend configuration

### Database Backup

```bash
# Backup database
cp copilot-sdk_customer_support.db copilot-sdk_customer_support.db.backup

# Restore from backup
cp copilot-sdk_customer_support.db.backup copilot-sdk_customer_support.db
```

---

## ✨ Next Steps

1. ✅ Complete installation
2. ✅ Run application
3. ✅ Register and login
4. ✅ Create test ticket
5. ✅ Explore all features
6. ✅ Read help documentation
7. ✅ Customize configuration
8. ✅ Deploy to production

---

## 📞 Support

If you encounter issues:

1. Check this troubleshooting guide
2. Review application Help page
3. Check API documentation
4. Review backend logs
5. Contact support: support@copilot-sdk-support.com

---

**Happy setup!** 🎉

Last Updated: 2024
