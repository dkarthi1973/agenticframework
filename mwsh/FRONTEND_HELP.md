# Frontend Help Guide - Proactive Middleware Self-Healing Platform

**Version**: 1.0.1  
**Last Updated**: March 17, 2024  
**Platform**: Windows 10/11 Compatible

---

## Table of Contents

1. [Dashboard Overview](#dashboard-overview)
2. [Creating Tickets](#creating-tickets)
3. [Executing Remediation](#executing-remediation)
4. [Feature Guide](#feature-guide)
5. [Common Workflows](#common-workflows)
6. [Troubleshooting](#troubleshooting)

---

## Dashboard Overview

### Main Interface

When you open the dashboard at `http://localhost:8501`, you'll see:

**Left Sidebar**: Navigation menu with 8 main sections
- 📊 Dashboard
- 🖥️ Middleware
- 🔮 Predictions
- 🔧 Remediation
- 🚨 Incidents
- 📋 Agent Logs
- ⚙️ Settings
- 📖 Help

**Top Bar**: Streamlit header with refresh and menu options

**Main Content Area**: Changes based on selected page

### Quick Actions

In the sidebar, you'll find:
- **🔄 Refresh Data**: Clears cache and reloads all data
- **📖 Show Help**: Opens help documentation

---

## Creating Tickets

### What is a Ticket?

A ticket (also called an incident) is a ServiceNow record that tracks:
- Issue description
- Affected middleware
- Severity level
- Status (Open/Resolved)
- Resolution details

### Method 1: Manual Ticket Creation (Recommended for Custom Issues)

#### Step 1: Navigate to Incidents Tab

1. Click **"Incidents"** in the left sidebar
2. You'll see the Incidents page with:
   - List of existing incidents
   - Filter options (All, Open, Resolved)
   - "Create New Incident" section at the bottom

#### Step 2: Fill in Ticket Details

Scroll to the **"Create New Incident"** section and fill in:

**Field 1: Middleware Instance** (Dropdown)
- Click the dropdown to select a middleware instance
- Shows all active instances (e.g., Apache-Prod-1, Tomcat-Dev-1)
- Example: Select "Apache-Prod-1"

**Field 2: Incident Title** (Text Input)
- Brief description of the issue
- Should be clear and concise
- Examples:
  - "SSL Certificate Expiring Soon"
  - "High CPU Usage Detected"
  - "Disk Space Running Low"
  - "Service Restart Required"
  - "Memory Leak Suspected"

**Field 3: Severity** (Dropdown)
- Select the severity level:
  - **Low**: Minor issues, no immediate action needed
    - Example: Old log files accumulating
  - **Medium**: Should be addressed soon
    - Example: CPU usage at 75%
  - **High**: Requires immediate attention
    - Example: SSL certificate expires in 7 days
  - **Critical**: Urgent, impacts production
    - Example: Disk space at 95%, service down

**Field 4: Description** (Text Area)
- Detailed information about the issue
- Include:
  - What is the problem?
  - When did it occur?
  - What are the symptoms?
  - Any error messages?
- Examples:
  ```
  SSL certificate for Apache-Prod-1 expires on 2024-04-15.
  This requires renewal to prevent service interruption.
  Current certificate: CN=apache.example.com
  ```
  
  ```
  High CPU usage detected on Tomcat-Dev-1.
  CPU usage: 85%
  Memory usage: 78%
  Request count: 5000/min
  Error rate: 2%
  ```

#### Step 3: Submit the Ticket

1. Click the **"Create Incident"** button
2. Wait for confirmation message
3. You'll see:
   - ✓ Success message with ticket ID (e.g., "INC0012345")
   - Or error message if something went wrong

#### Step 4: Verify Ticket Creation

1. The new ticket appears in the incidents list above
2. Status shows as "Open"
3. You can click on it to view details

#### Example Ticket Creation Workflow

```
Step 1: Click "Incidents" in sidebar
Step 2: Scroll to "Create New Incident"
Step 3: Select Middleware: "Apache-Prod-1"
Step 4: Enter Title: "SSL Certificate Renewal Required"
Step 5: Select Severity: "High"
Step 6: Enter Description: "SSL certificate expires in 30 days"
Step 7: Click "Create Incident"
Result: ✓ Incident created: INC0012345
```

---

### Method 2: Create Ticket from Prediction (Automatic)

#### Step 1: Go to Predictions Tab

1. Click **"Predictions"** in the left sidebar
2. You'll see a list of predicted issues
3. Each prediction shows:
   - Issue type (SSL expiry, High CPU, etc.)
   - Severity (🔴 Critical or 🟡 Warning)
   - Confidence score (0-100%)
   - Time to failure (hours)
   - Affected middleware

#### Step 2: Review the Prediction

Click on any prediction to expand it and see:
- **Severity**: How serious is the issue?
- **Confidence**: How confident is the AI? (higher = more likely)
- **Time to Failure**: How many hours until the issue occurs?
- **Status**: Current status of the prediction
- **Description**: Details about the predicted issue

#### Step 3: Create Incident from Prediction

1. Click the **"Create Incident from Prediction"** button
2. The system automatically:
   - Creates a ticket with relevant details
   - Sets severity based on prediction confidence
   - Links to the affected middleware
   - Schedules automatic remediation

#### Step 4: Monitor the Ticket

1. Go to **"Incidents"** tab
2. Find your newly created ticket
3. Status shows as "Open"
4. Check **"Remediation"** tab to see scheduled fixes

#### Example Prediction to Ticket Workflow

```
Step 1: Click "Predictions" in sidebar
Step 2: See prediction: "SSL Certificate Expiry (Apache-Prod-1)"
        Confidence: 95%
        Time to Failure: 48 hours
Step 3: Click "Create Incident from Prediction"
Result: ✓ Incident created: INC0012346
        Remediation automatically scheduled
        Status: Open
```

---

### Method 3: Create Ticket Manually from Middleware

#### Step 1: Go to Middleware Tab

1. Click **"Middleware"** in the left sidebar
2. See list of active middleware instances

#### Step 2: Identify Issue

1. Click on a middleware instance to expand it
2. Review its metrics:
   - CPU usage
   - Memory usage
   - Disk usage
   - Last health check
3. Identify any issues

#### Step 3: Create Incident

1. Go to **"Incidents"** tab
2. Manually create a ticket for the issue
3. Reference the middleware instance and metrics

---

## Executing Remediation

### What is Remediation?

Remediation is the automatic execution of fixes for predicted or detected issues. The platform has 7 types of remediation actions:

| # | Action | Purpose | Playbook |
|---|--------|---------|----------|
| 1 | **SSL Certificate Renewal** | Renews expiring certificates | renew_ssl_certificate.yml |
| 2 | **Service Restart** | Restarts unresponsive services | restart_service.yml |
| 3 | **Performance Optimization** | Tunes middleware settings | optimize_performance.yml |
| 4 | **Log Cleanup** | Removes old logs to free space | cleanup_logs.yml |
| 5 | **Error Analysis** | Analyzes error logs | analyze_logs.yml |
| 6 | **Security Patching** | Applies security updates | apply_security_patch.yml |
| 7 | **Configuration Restore** | Restores known-good config | restore_configuration.yml |

### Method 1: Automatic Remediation (Recommended)

#### Step 1: Enable Auto-Remediation

1. Click **"Settings"** in the left sidebar
2. Scroll to **"Remediation Configuration"**
3. Check the box: **"Enable Auto-Remediation"**
4. Click **"Save Settings"**

#### Step 2: Let the System Work

Once enabled:
1. When a prediction is made, remediation is automatically scheduled
2. Check **"Remediation"** tab to see pending actions
3. Status changes: Pending → In Progress → Completed
4. Ticket status updates to "Resolved"

#### Step 3: Monitor Progress

1. Go to **"Remediation"** tab
2. View the action queue:
   - **⏱️ Pending**: Waiting to execute
   - **⏳ In Progress**: Currently running
   - **✓ Completed**: Successfully finished
3. Click on any action to see details
4. Check **"Agent Logs"** to see execution details

#### Example Auto-Remediation Workflow

```
11:00 AM - Prediction detected: SSL Certificate Expiry
11:05 AM - Remediation automatically scheduled
11:10 AM - Playbook execution starts
          Status: In Progress
11:15 AM - SSL certificate renewed
          Status: Completed
11:20 AM - Incident ticket resolved automatically
          Status: Resolved
```

---

### Method 2: Manual Remediation Execution

#### Step 1: Go to Predictions Tab

1. Click **"Predictions"** in the left sidebar
2. Find the issue you want to fix
3. Click on it to expand

#### Step 2: Review Details

Check:
- Issue type
- Confidence score
- Time to failure
- Affected middleware
- Recommended action

#### Step 3: Execute Remediation

1. Click **"Execute Remediation"** button
2. Select the remediation action from dropdown
3. Review parameters
4. Click **"Schedule Action"**

#### Step 4: Monitor Execution

1. Go to **"Remediation"** tab
2. Find your action in the queue
3. Watch status change as it executes
4. Check **"Agent Logs"** for details

---

### Method 3: Manual Playbook Execution

#### Step 1: Go to Remediation Tab

1. Click **"Remediation"** in the left sidebar
2. Scroll to **"Execute Custom Playbook"** section

#### Step 2: Select Playbook

Choose from 7 available playbooks:
1. renew_ssl_certificate.yml
2. restart_service.yml
3. optimize_performance.yml
4. cleanup_logs.yml
5. analyze_logs.yml
6. apply_security_patch.yml
7. restore_configuration.yml

#### Step 3: Configure Parameters

**Field 1: Middleware Name** (Text Input)
- Enter the name of the middleware instance
- Example: "Apache-Prod-1"
- Must match exactly

**Field 2: Parameters** (JSON)
- Advanced configuration (optional)
- Format: JSON object
- Default: `{}`
- Example:
  ```json
  {
    "timeout": 300,
    "retry_count": 3,
    "backup": true
  }
  ```

#### Step 4: Execute

1. Click **"Execute Playbook"** button
2. Wait for execution to complete
3. Check result status:
   - ✓ Success
   - ✗ Failed
   - ⏳ In Progress

#### Step 5: Review Results

1. Check **"Remediation"** tab for action details
2. Check **"Agent Logs"** for execution logs
3. Check **"Incidents"** tab for ticket status updates

#### Example Manual Playbook Execution

```
Step 1: Click "Remediation" in sidebar
Step 2: Scroll to "Execute Custom Playbook"
Step 3: Select: renew_ssl_certificate.yml
Step 4: Enter Middleware Name: Apache-Prod-1
Step 5: Leave Parameters as {}
Step 6: Click "Execute Playbook"
Result: ✓ Playbook executed successfully
        Status: Completed
        SSL certificate renewed
```

---

## Feature Guide

### 1. Dashboard

**Purpose**: Overview of system health

**What you see**:
- System Status (Healthy/Warning/Critical)
- Total Instances
- Active Predictions
- Resolved Issues
- Average CPU/Memory/Disk usage

**What to do**:
1. Check status cards for overall health
2. Review metrics for any warnings
3. Click on metrics to drill down

---

### 2. Middleware Management

**Purpose**: Add and manage middleware instances

**How to add**:
1. Fill in instance details
2. Click "Add Instance"
3. Wait for first health check

**What you see**:
- List of all instances
- Health status
- Current metrics
- Last health check time

---

### 3. Predictions

**Purpose**: View predicted issues

**What you see**:
- List of predicted issues
- Confidence scores
- Time to failure
- Severity levels

**What to do**:
1. Review predictions
2. Create incidents from predictions
3. Schedule remediation

---

### 4. Remediation

**Purpose**: Track and execute fixes

**What you see**:
- Remediation action queue
- Status of each action
- Execution details
- Results

**What to do**:
1. Monitor pending actions
2. Execute custom playbooks
3. Review completed actions

---

### 5. Incidents

**Purpose**: Manage ServiceNow tickets

**What you see**:
- List of all incidents
- Ticket IDs
- Severity levels
- Status (Open/Resolved)
- Creation/resolution times

**What to do**:
1. Create new incidents
2. Filter by status
3. Review incident details

---

### 6. Agent Logs

**Purpose**: Monitor autonomous agents

**What you see**:
- Recent agent activities
- Agent names
- Actions performed
- Status (Success/Error)
- Timestamps

**What to do**:
1. Monitor agent activities
2. Filter by agent or status
3. Review error logs

---

### 7. Settings

**Purpose**: Configure platform behavior

**What you can configure**:
- Monitoring interval
- Alert thresholds (CPU, Memory, Disk)
- SSL expiry warning period
- Prediction confidence threshold
- Auto-remediation (On/Off)
- Mock mode (On/Off)

**How to change**:
1. Adjust sliders or toggles
2. Click "Save Settings"
3. Changes take effect immediately

---

## Common Workflows

### Workflow 1: Respond to a Prediction

**Scenario**: You see a prediction for SSL certificate expiry

**Steps**:
1. Go to **Predictions** tab
2. Find SSL certificate expiry prediction
3. Review confidence and time to failure
4. Click **"Create Incident from Prediction"**
5. Go to **Incidents** tab to verify
6. Go to **Remediation** tab to see scheduled fix
7. Wait for automatic execution
8. Check **Agent Logs** for completion

**Expected Timeline**:
- Prediction detected: 11:00 AM
- Incident created: 11:05 AM
- Remediation scheduled: 11:10 AM
- Execution completed: 11:15 AM
- Incident resolved: 11:20 AM

---

### Workflow 2: Handle High CPU Usage

**Scenario**: CPU usage is at 85%

**Steps**:
1. Go to **Dashboard**
2. See high CPU usage alert
3. Go to **Predictions** tab
4. Find high CPU prediction
5. Create incident from prediction
6. System automatically schedules optimization
7. Go to **Remediation** tab
8. Wait for execution
9. Check **Dashboard** for CPU improvement

---

### Workflow 3: Manage Disk Space

**Scenario**: Disk usage is at 92%

**Steps**:
1. Go to **Middleware** tab
2. Find instance with high disk usage
3. Go to **Incidents** tab
4. Create manual incident: "Disk Space Cleanup Required"
5. Set severity to "High"
6. Go to **Remediation** tab
7. Execute playbook: cleanup_logs.yml
8. Wait for completion
9. Check disk usage improvement

---

### Workflow 4: Review Weekly Report

**Scenario**: You need to report on platform effectiveness

**Steps**:
1. Go to **Dashboard**
2. Note key metrics:
   - Total instances monitored
   - Active predictions
   - Resolved issues
3. Go to **Incidents** tab
4. Count open vs. resolved tickets
5. Go to **Remediation** tab
6. Count completed actions
7. Go to **Agent Logs** tab
8. Review agent activity

**Sample Report**:
```
Weekly Report (March 10-17)

Metrics:
- Instances Monitored: 4
- Predictions Made: 8
- Issues Prevented: 6
- Tickets Avoided: 6
- Time Saved: 3-4.5 hours

Remediation Actions:
- SSL Renewals: 2
- Service Restarts: 1
- Log Cleanups: 2
- Performance Optimizations: 1

Incidents:
- Created: 6
- Resolved: 6
- Open: 0
- Average Resolution Time: 15 minutes
```

---

## Troubleshooting

### Issue 1: Dashboard Won't Load

**Symptoms**: Blank page or connection error

**Solutions**:
1. Check if backend is running
2. Check if frontend is running
3. Try accessing `http://localhost:8501` directly
4. Restart both services
5. Wait 30 seconds for services to start

---

### Issue 2: No Data Showing

**Symptoms**: Dashboard is empty, no instances visible

**Solutions**:
1. Generate mock data:
   ```batch
   python generate_mock_data.py
   ```
2. Refresh the dashboard (F5)
3. Wait 30 seconds for data to load
4. Add a new instance manually

---

### Issue 3: Ticket Creation Fails

**Symptoms**: Error when creating incident

**Solutions**:
1. Verify middleware instance exists
2. Check all required fields are filled
3. Verify backend is running
4. Check browser console (F12) for errors
5. Try refreshing the page

---

### Issue 4: Remediation Not Executing

**Symptoms**: Remediation actions stay in "Pending"

**Solutions**:
1. Check if auto-remediation is enabled
2. Check Agent Logs for errors
3. Verify middleware instance is active
4. Try manual execution
5. Check backend logs

---

### Issue 5: Predictions Not Appearing

**Symptoms**: No predictions in Predictions tab

**Solutions**:
1. Wait 5-10 minutes for first prediction
2. Add more middleware instances
3. Generate mock data
4. Check Agent Logs for prediction agent status
5. Verify prediction confidence threshold in Settings

---

### Issue 6: Slow Performance

**Symptoms**: Dashboard is slow or laggy

**Solutions**:
1. Close other applications
2. Reduce monitoring interval in Settings
3. Clear browser cache (Ctrl+Shift+Delete)
4. Restart the platform
5. Check system resources

---

## Tips & Best Practices

### 1. Regular Monitoring
- Check Dashboard daily
- Review Predictions weekly
- Monitor Agent Logs regularly

### 2. Threshold Configuration
- Set thresholds based on your environment
- CPU: 75-80%
- Memory: 80-85%
- Disk: 85-90%
- SSL Expiry: 30 days

### 3. Incident Management
- Review resolved incidents weekly
- Look for patterns
- Adjust thresholds if needed

### 4. Remediation
- Test playbooks in development first
- Monitor application behavior after fixes
- Adjust parameters if needed

### 5. Security
- Keep Python and dependencies updated
- Use on internal networks only
- Backup database regularly

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `F5` | Refresh page |
| `Ctrl+Shift+Delete` | Clear browser cache |
| `F12` | Open browser console |
| `Ctrl+C` | Stop backend/frontend |

---

## Getting Help

### Built-in Help
- Click **"Help"** tab on each page
- Review **FAQ** section
- Check **Troubleshooting** guide

### Documentation
- QUICK_START.md - 5-minute guide
- USER_GUIDE.md - Complete guide
- SETUP_GUIDE.md - Installation
- ARCHITECTURE.md - Technical details

### Support
1. Check help sections
2. Review Agent Logs for errors
3. Check browser console (F12)
4. Verify all dependencies installed
5. Ensure ports 8000 and 8501 available

---

**Version**: 1.0.1  
**Status**: Production Ready  
**Last Updated**: March 17, 2024

For more information, see the complete USER_GUIDE.md file.
