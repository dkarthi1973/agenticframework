# Proactive Middleware Self-Healing Platform - User Guide

**Version**: 1.0.1  
**Last Updated**: March 17, 2024  
**Platform**: Windows 10/11 Compatible

---

## Table of Contents

1. [Installation & Setup](#installation--setup)
2. [Starting the Platform](#starting-the-platform)
3. [Dashboard Overview](#dashboard-overview)
4. [How to Use Each Feature](#how-to-use-each-feature)
5. [Common Tasks](#common-tasks)
6. [Troubleshooting](#troubleshooting)
7. [Best Practices](#best-practices)
8. [FAQ](#faq)

---

## Installation & Setup

### Prerequisites

- **Windows 10 or Windows 11**
- **Python 3.13** (or 3.11+)
- **Administrator access** (for first-time setup)
- **Minimum 500 MB** free disk space
- **Ports 8000 and 8501** available (not in use)

### Step 1: Extract the Zip File

1. Download `middleware-self-healing-v1.1-final.zip`
2. Right-click the zip file → **Extract All**
3. Choose a location (e.g., `C:\middleware-platform`)
4. Click **Extract**

### Step 2: Install Python Dependencies

1. Open **Command Prompt** as Administrator
   - Press `Win + R`
   - Type `cmd`
   - Press `Ctrl + Shift + Enter`

2. Navigate to the extracted folder:
   ```batch
   cd C:\middleware-platform\middleware-self-healing
   ```

3. Run the installation script:
   ```batch
   install.bat
   ```

   **What it does**:
   - Installs FastAPI
   - Installs Streamlit
   - Installs Plotly, Pandas, Requests
   - Installs all required dependencies

   **Expected output**:
   ```
   Installing Python dependencies...
   Successfully installed fastapi uvicorn streamlit plotly pandas requests
   ✓ Installation complete!
   ```

### Step 3: Verify Installation

1. In the same Command Prompt, verify Python version:
   ```batch
   python --version
   ```
   Should show: `Python 3.13.x` or higher

2. Verify pip packages:
   ```batch
   pip list
   ```
   Should show FastAPI, Streamlit, Plotly, Pandas, Requests

---

## Starting the Platform

### Method 1: Using Batch Scripts (Recommended)

#### Step 1: Start the Backend

1. Open **Command Prompt** (regular, not admin)
2. Navigate to the project folder:
   ```batch
   cd C:\middleware-platform\middleware-self-healing
   ```
3. Run the backend startup script:
   ```batch
   start_backend.bat
   ```

   **Expected output**:
   ```
   Starting FastAPI Backend Server...
   INFO:     Uvicorn running on http://127.0.0.1:8000
   INFO:     Application startup complete
   ```

   **Keep this window open** - the backend must keep running

#### Step 2: Start the Frontend

1. Open a **new Command Prompt** window
2. Navigate to the same folder:
   ```batch
   cd C:\middleware-platform\middleware-self-healing
   ```
3. Run the frontend startup script:
   ```batch
   start_frontend.bat
   ```

   **Expected output**:
   ```
   Starting Streamlit Frontend Dashboard...
   You can now view your Streamlit app in your browser.
   Local URL: http://localhost:8501
   ```

4. Your browser should automatically open the dashboard at `http://localhost:8501`
   - If not, manually open: `http://localhost:8501`

### Method 2: Manual Startup (Advanced)

If the batch scripts don't work, try manual startup:

**Terminal 1 - Backend**:
```batch
cd C:\middleware-platform\middleware-self-healing
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 - Frontend**:
```batch
cd C:\middleware-platform\middleware-self-healing
streamlit run frontend/app.py
```

### Stopping the Platform

1. **Backend**: Press `Ctrl + C` in the backend Command Prompt window
2. **Frontend**: Press `Ctrl + C` in the frontend Command Prompt window
3. Close both windows

---

## Dashboard Overview

### Main Interface

When you open `http://localhost:8501`, you'll see the Streamlit dashboard with a sidebar menu.

### Sidebar Navigation

The left sidebar contains 7 main sections:

```
🏠 Dashboard
📊 Middleware
🔮 Predictions
🔧 Remediation
🚨 Incidents
📋 Agent Logs
⚙️ Settings
```

---

## How to Use Each Feature

### 1. Dashboard (Home)

**Purpose**: Overview of system health and key metrics

**What you see**:
- **System Status**: Overall health (Healthy/Warning/Critical)
- **Total Instances**: Number of middleware instances being monitored
- **Active Predictions**: Number of predicted issues
- **Resolved Issues**: Number of automatically fixed problems
- **Key Metrics**: CPU, Memory, Disk usage across all instances

**What to do**:
1. Click **Dashboard** in the sidebar
2. Review the status cards at the top
3. Check the health trend chart
4. Monitor real-time metrics

**Example**:
```
System Status: ⚠️ Warning
Total Instances: 4
Active Predictions: 2
Resolved Issues: 5

Recent Activity:
- Apache (prod-1): CPU 75%, Memory 82%
- Tomcat (dev-1): CPU 45%, Memory 60%
```

---

### 2. Middleware

**Purpose**: Manage and monitor individual middleware instances

**What you see**:
- List of all monitored middleware instances
- Health status of each instance
- Current metrics (CPU, Memory, Disk)
- Last health check time

**How to Add a New Middleware Instance**:

1. Click **Middleware** in the sidebar
2. Scroll to **Add New Middleware Instance**
3. Fill in the form:
   - **Name**: e.g., "Apache-Production-1"
   - **Type**: Select from dropdown (Apache, Tomcat, WebSphere, WebLogic)
   - **Host**: IP address or hostname (e.g., 192.168.1.100)
   - **Port**: Service port (e.g., 80 for Apache, 8080 for Tomcat)
4. Click **Add Instance**

**Example**:
```
Name: Apache-Production-1
Type: Apache
Host: 192.168.1.100
Port: 80
```

**How to View Instance Details**:

1. Click on any instance in the list
2. View detailed metrics:
   - CPU Usage
   - Memory Usage
   - Disk Usage
   - Request Count
   - Error Count
   - Response Time
   - SSL Certificate Expiry

**How to Remove an Instance**:

1. Find the instance in the list
2. Click the **Delete** button
3. Confirm deletion

---

### 3. Predictions

**Purpose**: View AI-predicted issues before they occur

**What you see**:
- List of predicted issues
- Confidence score (0-100%)
- Predicted time to failure (hours)
- Severity level (Warning/Critical)
- Issue type

**How to Review Predictions**:

1. Click **Predictions** in the sidebar
2. View the prediction list with:
   - **Issue Type**: SSL Certificate Expiry, High CPU, High Memory, etc.
   - **Severity**: Color-coded (Yellow=Warning, Red=Critical)
   - **Confidence**: How confident the AI is (higher = more likely)
   - **Time to Failure**: Hours until issue occurs (27-72 hours)

**Example Predictions**:
```
1. SSL Certificate Expiry (Apache-Prod-1)
   Severity: 🔴 Critical
   Confidence: 95%
   Time to Failure: 48 hours

2. High Memory Usage (Tomcat-Dev-1)
   Severity: 🟡 Warning
   Confidence: 78%
   Time to Failure: 36 hours

3. Disk Space Low (WebLogic-Prod-2)
   Severity: 🔴 Critical
   Confidence: 92%
   Time to Failure: 24 hours
```

**How to Take Action on a Prediction**:

1. Find the prediction you want to address
2. Click on it to see details
3. The system will automatically schedule remediation
4. Check **Remediation** tab to see scheduled actions

---

### 4. Remediation

**Purpose**: View and manage automatic remediation actions

**What you see**:
- List of scheduled remediation actions
- Action type (SSL renewal, restart, cleanup, etc.)
- Status (Pending, In Progress, Completed)
- Playbook being executed
- Execution time

**Available Remediation Actions**:

| Action | Description | Playbook |
|--------|-------------|----------|
| **SSL Certificate Renewal** | Automatically renews expiring SSL certificates | renew_ssl_certificate.yml |
| **Service Restart** | Restarts unresponsive middleware services | restart_service.yml |
| **Performance Optimization** | Tunes middleware for better performance | optimize_performance.yml |
| **Log Cleanup** | Removes old logs to free disk space | cleanup_logs.yml |
| **Error Analysis** | Analyzes error logs and suggests fixes | analyze_logs.yml |
| **Security Patching** | Applies security updates | apply_security_patch.yml |
| **Configuration Restore** | Restores known-good configuration | restore_configuration.yml |

**How to View Remediation Status**:

1. Click **Remediation** in the sidebar
2. View the action queue:
   - **Pending**: Waiting to execute
   - **In Progress**: Currently running
   - **Completed**: Successfully finished
3. Click on any action to see details

**Example**:
```
Remediation Actions Queue:

1. SSL Certificate Renewal (Apache-Prod-1)
   Status: ✓ Completed
   Playbook: renew_ssl_certificate.yml
   Executed: 2024-03-17 10:30 AM

2. Service Restart (Tomcat-Dev-1)
   Status: ⏳ In Progress
   Playbook: restart_service.yml
   Started: 2024-03-17 11:15 AM

3. Log Cleanup (WebLogic-Prod-2)
   Status: ⏱️ Pending
   Playbook: cleanup_logs.yml
   Scheduled: 2024-03-17 02:00 PM
```

---

### 5. Incidents

**Purpose**: Track ServiceNow incidents created by the platform

**What you see**:
- List of all incidents
- Ticket ID
- Severity level
- Status (Open/Resolved)
- Associated middleware instance
- Creation and resolution time

**How to View Incidents**:

1. Click **Incidents** in the sidebar
2. View all incidents with:
   - **Ticket ID**: ServiceNow ticket number
   - **Middleware**: Which instance the incident is for
   - **Severity**: High/Medium/Low
   - **Status**: Open or Resolved
   - **Created**: When the incident was created
   - **Resolved**: When it was fixed (if resolved)

**Example**:
```
Incidents:

1. INC0012345
   Middleware: Apache-Prod-1
   Title: SSL Certificate Expiring Soon
   Severity: 🔴 High
   Status: ✓ Resolved
   Created: 2024-03-17 09:00 AM
   Resolved: 2024-03-17 10:30 AM

2. INC0012346
   Middleware: Tomcat-Dev-1
   Title: High Memory Usage Detected
   Severity: 🟡 Medium
   Status: 🔄 Open
   Created: 2024-03-17 11:00 AM
```

---

### 6. Agent Logs

**Purpose**: Monitor autonomous agent activities

**What you see**:
- Log entries from each agent
- Agent name (Monitoring, Prediction, Remediation, ServiceNow)
- Action performed
- Status (Success/Error)
- Timestamp

**Available Agents**:

| Agent | Role | Actions |
|-------|------|---------|
| **Monitoring Agent** | Collects health metrics | health_check, collect_metrics |
| **Prediction Agent** | Predicts failures | analyze_trends, predict_issues |
| **Remediation Agent** | Executes fixes | execute_playbook, schedule_action |
| **ServiceNow Agent** | Creates/updates tickets | create_incident, update_status |

**How to View Agent Logs**:

1. Click **Agent Logs** in the sidebar
2. View recent activities:
   - **Agent**: Which agent performed the action
   - **Action**: What it did
   - **Status**: Success or Error
   - **Time**: When it happened
   - **Details**: Additional information

**Example**:
```
Agent Logs:

[11:45 AM] Monitoring Agent - health_check - ✓ Success
          Checked 4 instances, all responding

[11:40 AM] Prediction Agent - predict_issues - ✓ Success
          Found 2 potential issues in next 48 hours

[11:35 AM] Remediation Agent - execute_playbook - ✓ Success
          Executed renew_ssl_certificate.yml on Apache-Prod-1

[11:30 AM] ServiceNow Agent - create_incident - ✓ Success
          Created ticket INC0012346 for high memory usage

[11:25 AM] Monitoring Agent - collect_metrics - ✓ Success
          Collected metrics from all instances
```

---

### 7. Settings

**Purpose**: Configure platform behavior and thresholds

**What you see**:
- Configuration options
- Alert thresholds
- Monitoring intervals
- Remediation settings

**Available Settings**:

| Setting | Default | Range | Description |
|---------|---------|-------|-------------|
| **Monitoring Interval** | 5 minutes | 1-60 min | How often to check health |
| **CPU Alert Threshold** | 80% | 50-95% | Alert when CPU exceeds this |
| **Memory Alert Threshold** | 85% | 50-95% | Alert when memory exceeds this |
| **Disk Alert Threshold** | 90% | 50-95% | Alert when disk exceeds this |
| **SSL Expiry Warning** | 30 days | 7-90 days | Alert when SSL expires soon |
| **Prediction Confidence** | 70% | 50-95% | Minimum confidence for predictions |
| **Auto-Remediation** | Enabled | On/Off | Automatically fix issues |
| **Mock Mode** | Enabled | On/Off | Use mock Ansible (testing) |

**How to Change Settings**:

1. Click **Settings** in the sidebar
2. Adjust sliders or toggle switches:
   - Move slider to change threshold
   - Click toggle to enable/disable
3. Click **Save Settings**
4. Changes take effect immediately

**Example Settings Configuration**:
```
Monitoring Interval: 5 minutes
CPU Alert Threshold: 80%
Memory Alert Threshold: 85%
Disk Alert Threshold: 90%
SSL Expiry Warning: 30 days
Prediction Confidence: 70%
Auto-Remediation: ✓ Enabled
Mock Mode: ✓ Enabled
```

---

## Common Tasks

### Task 1: Add Your First Middleware Instance

**Scenario**: You want to monitor your Apache web server

**Steps**:

1. Go to **Middleware** tab
2. Scroll to "Add New Middleware Instance"
3. Enter:
   - **Name**: "Apache-WebServer-01"
   - **Type**: Select "Apache"
   - **Host**: "192.168.1.50"
   - **Port**: "80"
4. Click **Add Instance**
5. Wait 30 seconds for first health check
6. Refresh page to see the instance in the list

**Expected Result**:
```
✓ Instance added successfully
✓ First health check performed
✓ Instance appears in the list with status
```

---

### Task 2: Monitor Health Metrics

**Scenario**: You want to check the health of all middleware

**Steps**:

1. Go to **Dashboard** tab
2. Review the status cards:
   - System Status
   - Total Instances
   - Active Predictions
   - Resolved Issues
3. Scroll down to see the health trend chart
4. Hover over the chart to see detailed metrics

**What to Look For**:
```
✓ Green: All metrics normal
⚠️ Yellow: One or more metrics above warning threshold
🔴 Red: One or more metrics critical
```

---

### Task 3: Respond to a Prediction

**Scenario**: The system predicts SSL certificate expiry in 48 hours

**Steps**:

1. Go to **Predictions** tab
2. Find the SSL certificate expiry prediction
3. Review:
   - Confidence score (should be >70%)
   - Time to failure (48 hours)
   - Affected middleware
4. The system automatically schedules remediation
5. Go to **Remediation** tab to see the scheduled action
6. Wait for execution or manually trigger

**Expected Timeline**:
```
11:00 AM - Prediction detected
11:05 AM - Remediation scheduled
11:10 AM - Playbook execution starts
11:15 AM - SSL certificate renewed
11:20 AM - Incident resolved
```

---

### Task 4: Review Completed Actions

**Scenario**: You want to see what the system has fixed

**Steps**:

1. Go to **Remediation** tab
2. Filter by **Status: Completed**
3. Review each completed action:
   - Action type
   - Execution time
   - Result
4. Go to **Incidents** tab
5. Filter by **Status: Resolved**
6. See corresponding resolved tickets

**Example Report**:
```
Completed Remediation Actions (Last 7 Days):

1. SSL Certificate Renewal - 5 times
2. Service Restart - 3 times
3. Log Cleanup - 8 times
4. Performance Optimization - 2 times
5. Error Analysis - 4 times

Total Issues Prevented: 22
Total Tickets Avoided: 22
Time Saved: 11-16.5 hours
```

---

### Task 5: Generate a Report

**Scenario**: You need to report on platform effectiveness

**Steps**:

1. Go to **Dashboard** tab
2. Note the key metrics:
   - Total instances monitored
   - Active predictions
   - Resolved issues
   - Ticket avoidance rate
3. Go to **Remediation** tab
4. Count completed actions
5. Go to **Incidents** tab
6. Count resolved vs. open tickets

**Sample Report**:
```
Proactive Middleware Self-Healing Platform - Weekly Report

Period: March 10-17, 2024

Key Metrics:
- Middleware Instances Monitored: 4
- Predictions Made: 8
- Issues Prevented: 6
- Tickets Avoided: 6
- Time Saved: 3-4.5 hours
- Uptime: 99.8%

Remediation Actions:
- SSL Renewals: 2
- Service Restarts: 1
- Log Cleanups: 2
- Performance Optimizations: 1

Incidents:
- Created: 6
- Resolved: 6
- Open: 0
- Resolution Time: Average 15 minutes
```

---

## Troubleshooting

### Issue 1: Backend Won't Start

**Error**: `Port 8000 already in use`

**Solution**:
1. Check if another instance is running:
   ```batch
   netstat -ano | findstr :8000
   ```
2. If found, kill the process:
   ```batch
   taskkill /PID <PID> /F
   ```
3. Try starting again

---

### Issue 2: Frontend Won't Load

**Error**: `Connection refused` or blank page

**Solution**:
1. Verify backend is running (check backend window)
2. Verify frontend is running (check frontend window)
3. Try accessing `http://localhost:8501` directly
4. Restart both services:
   - Stop frontend (Ctrl+C)
   - Stop backend (Ctrl+C)
   - Start backend again
   - Start frontend again

---

### Issue 3: No Data Showing

**Error**: Dashboard is empty, no instances visible

**Solution**:
1. Generate mock data:
   ```batch
   python generate_mock_data.py
   ```
2. Refresh the dashboard (F5)
3. Wait 30 seconds for data to load
4. Add a new instance manually

---

### Issue 4: Python Module Not Found

**Error**: `ModuleNotFoundError: No module named 'fastapi'`

**Solution**:
1. Reinstall dependencies:
   ```batch
   install.bat
   ```
2. Or manually:
   ```batch
   pip install fastapi uvicorn streamlit plotly pandas requests
   ```
3. Restart the platform

---

### Issue 5: Database Error

**Error**: `sqlite3.OperationalError: database is locked`

**Solution**:
1. Stop both frontend and backend
2. Delete the database file:
   ```batch
   del data\middleware_platform.db
   ```
3. Restart the platform (new database will be created)
4. Generate mock data:
   ```batch
   python generate_mock_data.py
   ```

---

### Issue 6: Slow Performance

**Error**: Dashboard is slow or laggy

**Solution**:
1. Close other applications to free memory
2. Reduce monitoring interval in Settings
3. Clear browser cache (Ctrl+Shift+Delete)
4. Restart the platform
5. Check system resources:
   ```batch
   tasklist
   ```

---

## Best Practices

### 1. Regular Monitoring

- Check the **Dashboard** at least once daily
- Review **Predictions** to understand upcoming issues
- Monitor **Agent Logs** to see autonomous activities

### 2. Threshold Configuration

- Set thresholds based on your infrastructure
- CPU: 75-80% (depends on workload)
- Memory: 80-85% (depends on application)
- Disk: 85-90% (leave buffer for logs)
- SSL Expiry: 30 days (standard practice)

### 3. Incident Management

- Review resolved incidents weekly
- Look for patterns in issue types
- Adjust thresholds if too many false positives
- Document recurring issues

### 4. Remediation Actions

- Test playbooks in development first
- Review executed playbooks in logs
- Monitor application behavior after remediation
- Adjust playbook parameters if needed

### 5. Security

- Keep Python and dependencies updated
- Don't share the platform URL publicly
- Use on internal networks only
- Backup your database regularly:
  ```batch
  copy data\middleware_platform.db data\middleware_platform.db.backup
  ```

### 6. Maintenance

- Clear old logs monthly
- Archive old incidents quarterly
- Review and update playbooks regularly
- Test disaster recovery procedures

---

## FAQ

### Q1: How often does the system check middleware health?

**A**: By default, every 5 minutes. You can change this in **Settings** (1-60 minutes).

---

### Q2: How far in advance can the system predict failures?

**A**: Typically 27-72 hours, depending on the issue type and data patterns.

---

### Q3: Can I disable auto-remediation?

**A**: Yes, go to **Settings** and toggle **Auto-Remediation** off. Then you can manually trigger actions.

---

### Q4: What happens if remediation fails?

**A**: The system logs the failure, creates an incident ticket, and alerts you. You can then manually intervene.

---

### Q5: Can I add more than 4 middleware instances?

**A**: Yes, the system supports unlimited instances. Performance depends on your hardware.

---

### Q6: How do I backup my data?

**A**: Copy the database file:
```batch
copy data\middleware_platform.db data\middleware_platform.db.backup
```

---

### Q7: Can I restore from a backup?

**A**: Yes, stop the platform, replace the database file, and restart:
```batch
copy data\middleware_platform.db.backup data\middleware_platform.db
```

---

### Q8: How do I integrate with real Ansible?

**A**: Edit `backend/config.py` and set:
```python
ANSIBLE_MOCK_EXECUTION = False
ANSIBLE_INVENTORY_PATH = "path/to/your/inventory.ini"
```

---

### Q9: Can I use PostgreSQL instead of SQLite?

**A**: Yes, for production. Edit `backend/config.py` and update the database connection string.

---

### Q10: How do I export reports?

**A**: Currently, you can screenshot the dashboard or copy data from the tables. Future versions will have export functionality.

---

## Getting Help

### Documentation

- **SETUP_GUIDE.md**: Installation and configuration
- **ARCHITECTURE.md**: System design and components
- **TESTING_REPORT.md**: Test results and validation
- **RELEASE_NOTES.md**: What's new and fixes

### Support Resources

1. Check the troubleshooting section above
2. Review agent logs for error details
3. Check browser console (F12) for JavaScript errors
4. Verify all dependencies are installed
5. Ensure ports 8000 and 8501 are available

### Common Commands

```batch
# Check Python version
python --version

# List installed packages
pip list

# Install missing dependencies
pip install fastapi uvicorn streamlit plotly pandas requests

# Check if ports are in use
netstat -ano | findstr :8000
netstat -ano | findstr :8501

# Kill a process by PID
taskkill /PID <PID> /F

# Generate mock data
python generate_mock_data.py

# View database
sqlite3 data\middleware_platform.db
```

---

## Next Steps

1. **Installation**: Follow the installation steps above
2. **First Run**: Start the platform and explore the dashboard
3. **Add Instances**: Add your middleware instances
4. **Configure**: Adjust settings for your environment
5. **Monitor**: Watch predictions and remediation actions
6. **Optimize**: Fine-tune thresholds based on results

---

**Version**: 1.0.1  
**Last Updated**: March 17, 2024  
**Status**: Production Ready

For the latest updates and support, refer to the included documentation files.
