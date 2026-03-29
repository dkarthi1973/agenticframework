# Proactive Middleware Self-Healing Platform - Setup Guide

## Overview

The Proactive Middleware Self-Healing Platform is an AI-powered autonomous prevention system designed to eliminate ServiceNow incident tickets by detecting and resolving middleware issues before they impact users. This guide provides step-by-step instructions for setting up and running the platform on Windows.

## System Requirements

- **Operating System**: Windows 10 or Windows 11
- **Python**: Version 3.13 or higher
- **RAM**: Minimum 4GB (8GB recommended)
- **Disk Space**: Minimum 500MB
- **Network**: Internet access for initial setup

## Installation Steps

### Step 1: Install Python 3.13

1. Download Python 3.13 from [https://www.python.org/downloads/](https://www.python.org/downloads/)
2. Run the installer
3. **Important**: Check the box "Add Python 3.13 to PATH" during installation
4. Click "Install Now"
5. Verify installation by opening Command Prompt and running:
   ```
   python --version
   ```

### Step 2: Extract the Platform

1. Extract the `middleware-self-healing.zip` file to your desired location
2. Open Command Prompt and navigate to the extracted directory:
   ```
   cd path\to\middleware-self-healing
   ```

### Step 3: Install Dependencies

1. Run the installation script:
   ```
   install.bat
   ```
2. Wait for all dependencies to be installed. This may take 2-5 minutes.
3. You should see a message: "Installation completed successfully!"

### Step 4: Generate Mock Data (Optional)

To populate the database with sample data for demonstration:

```
python generate_mock_data.py
```

This will create sample middleware instances, health metrics, predictions, and incidents.

## Running the Platform

### Step 5: Start the Backend Server

1. Open a Command Prompt window
2. Navigate to the platform directory:
   ```
   cd path\to\middleware-self-healing
   ```
3. Run the backend startup script:
   ```
   start_backend.bat
   ```
4. You should see output similar to:
   ```
   Uvicorn running on http://127.0.0.1:8000
   ```
5. **Keep this window open** - the backend must remain running

### Step 6: Start the Frontend Dashboard

1. Open a **new** Command Prompt window
2. Navigate to the platform directory:
   ```
   cd path\to\middleware-self-healing
   ```
3. Run the frontend startup script:
   ```
   start_frontend.bat
   ```
4. You should see output similar to:
   ```
   You can now view your Streamlit app in your browser.
   Local URL: http://localhost:8501
   ```
5. Your default browser should automatically open the dashboard
6. If not, manually navigate to `http://localhost:8501`

## Platform Features

### Dashboard

The main dashboard provides a comprehensive overview of your middleware infrastructure:

- **Health Summary**: Visual representation of middleware status (Healthy, Degraded, Warning, Critical)
- **Key Metrics**: Total instances, healthy count, degraded count, warning count, critical count
- **Middleware Status**: Real-time status of all monitored middleware instances
- **Active Issues**: Count of pending predictions, remediation actions, and open incidents

### Middleware Management

Monitor and manage individual middleware instances:

- **Instances Tab**: View all middleware instances with their current status and metrics
- **Health Metrics Tab**: Detailed health metrics and trends for selected instances
- **Add New Instance**: Register new middleware instances for monitoring

### AI Predictions

View AI-generated predictions for potential failures:

- **Issue Type**: The type of issue predicted (e.g., SSL Certificate Expiry, High CPU Usage)
- **Severity**: Critical or Warning level
- **Confidence**: Confidence score of the prediction (0-100%)
- **ETA**: Estimated time until the issue occurs (in hours)

### Remediation Actions

Track and manage automated remediation actions:

- **Action Type**: The type of remediation being performed
- **Playbook**: The Ansible playbook being executed
- **Status**: Current status of the action (Pending, Executing, Completed)
- **Execute Button**: Manually trigger remediation actions

### ServiceNow Incidents

Monitor all created incidents:

- **Ticket ID**: Unique identifier for the incident
- **Middleware**: The affected middleware instance
- **Severity**: Incident severity level
- **Status**: Open or Resolved
- **Filter Options**: Filter by status and severity

### Agent Logs

View detailed logs of all agent activities:

- **Agent Name**: Which agent performed the action
- **Action**: What action was performed
- **Status**: Success or Error
- **Timestamp**: When the action was performed
- **Statistics**: Success rate and action counts

### Settings

View and understand platform configuration:

- **API Configuration**: Host, port, and version information
- **Monitoring Configuration**: Check intervals for different monitoring tasks
- **Thresholds**: Alert thresholds for various metrics
- **LLM Configuration**: AI model settings

## Architecture Overview

### Backend Components

**FastAPI Server** (`backend/main.py`)
- RESTful API for all platform operations
- Runs on http://127.0.0.1:8000
- Provides endpoints for middleware management, predictions, remediation, and incidents

**Database** (`data/middleware_platform.db`)
- SQLite database storing all platform data
- Tables for middleware instances, health metrics, predictions, remediation actions, and incidents
- Persistent storage across sessions

**Monitoring Engine** (`backend/monitoring.py`)
- Continuously monitors middleware health
- Collects and analyzes metrics
- Detects issues and anomalies

**Multi-Agent System** (`backend/agents.py`)
- **Monitoring Agent**: Performs health checks and issue detection
- **Prediction Agent**: Analyzes trends and predicts failures
- **Remediation Agent**: Plans and schedules remediation actions
- **ServiceNow Agent**: Creates and resolves incidents

**Ansible Integration** (`backend/ansible_executor.py`)
- Executes remediation playbooks
- Mock mode for testing (default)
- Real mode for production Ansible execution

### Frontend Components

**Streamlit Dashboard** (`frontend/app.py`)
- User-friendly web interface
- Real-time data visualization
- Interactive controls for managing the platform
- Runs on http://localhost:8501

### Playbooks

Located in `ansible/playbooks/`:
- `renew_ssl_certificate.yml`: Renews SSL certificates
- `optimize_performance.yml`: Optimizes middleware performance
- `restart_service.yml`: Safely restarts services
- `cleanup_logs.yml`: Cleans up old logs
- `analyze_logs.yml`: Analyzes logs for errors
- `apply_security_patch.yml`: Applies security patches
- `restore_configuration.yml`: Restores configuration from baseline

## Configuration

Edit `backend/config.py` to customize:

- **Monitoring Intervals**: How often to check health, predictions, and remediation
- **Alert Thresholds**: CPU, memory, disk, error rate, response time, SSL expiry
- **Middleware Instances**: Default instances to monitor
- **Ansible Settings**: Enable/disable mock mode, set playbook paths

## Troubleshooting

### Backend Won't Start

**Error**: "Address already in use"
- **Solution**: Port 8000 is already in use. Either:
  - Close the other application using port 8000
  - Change the port in `backend/config.py` and `start_backend.bat`

**Error**: "ModuleNotFoundError"
- **Solution**: Run `install.bat` again to ensure all dependencies are installed

### Frontend Won't Connect

**Error**: "Unable to load dashboard data"
- **Solution**: Ensure the backend is running (check the backend Command Prompt window)

**Error**: "Connection refused"
- **Solution**: Wait 5-10 seconds for the backend to fully start

### Database Issues

**Error**: "Database is locked"
- **Solution**: Close all instances of the platform and delete `data/middleware_platform.db`, then restart

## API Documentation

The platform provides a comprehensive REST API. Access the interactive API documentation:

- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

### Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/api/middleware` | GET | List all middleware instances |
| `/api/middleware` | POST | Create new middleware instance |
| `/api/predictions` | GET | Get pending predictions |
| `/api/remediation-actions` | GET | Get pending remediation actions |
| `/api/servicenow/incidents` | GET | Get all incidents |
| `/api/agent-logs` | GET | Get agent activity logs |

## Performance Considerations

- **Health Check Interval**: Default 60 seconds. Increase for large deployments
- **Database Size**: Monitor `data/middleware_platform.db` size. Archive old data if needed
- **Memory Usage**: Streamlit dashboard uses ~200MB RAM
- **Backend Memory**: FastAPI server uses ~100-150MB RAM

## Security Notes

- The platform runs in **mock mode** by default for safe testing
- Ansible playbooks are not executed on real systems in mock mode
- For production use, configure real Ansible inventory and credentials
- Ensure the platform runs on a secure, internal network
- Use environment variables for sensitive credentials

## Support and Troubleshooting

For issues or questions:

1. Check the agent logs in the dashboard
2. Review the backend console output for error messages
3. Verify all dependencies are installed: `pip list`
4. Ensure Python 3.13 is being used: `python --version`
5. Check that both backend and frontend are running

## Next Steps

1. **Explore the Dashboard**: Familiarize yourself with the interface
2. **Add Middleware Instances**: Register your actual middleware servers
3. **Configure Thresholds**: Adjust alert thresholds for your environment
4. **Enable Real Ansible**: Configure Ansible for real remediation (if desired)
5. **Integrate with ServiceNow**: Configure real ServiceNow credentials

## Additional Resources

- **FastAPI Documentation**: https://fastapi.tiangolo.com/
- **Streamlit Documentation**: https://docs.streamlit.io/
- **Ansible Documentation**: https://docs.ansible.com/
- **SQLite Documentation**: https://www.sqlite.org/docs.html

## Version Information

- **Platform Version**: 1.0.0
- **Python Version**: 3.13+
- **FastAPI Version**: 0.104.1
- **Streamlit Version**: 1.28.1
- **Last Updated**: March 2024
