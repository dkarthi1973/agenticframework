# Proactive Middleware Self-Healing Platform

An AI-powered autonomous prevention system designed to eliminate ServiceNow incident tickets by detecting and resolving middleware issues before they impact users or require manual intervention.

## Architecture Overview

This platform operates continuously in the background, monitoring infrastructure health, predicting failure, and executing corrective actions automatically.

### Tech Stack
- **Backend**: Python 3.13, FastAPI, Pydantic, SQLite3
- **AI/Agents**: LangGraph, Copilot SDK (gpt-4.1)
- **Frontend**: Streamlit
- **Integrations**: ServiceNow (Mock), Ansible (Mock execution on Linux)
- **Deployment**: Standalone Windows execution (No Docker/venv required)

## Directory Structure
- `backend/`: FastAPI application, LangGraph agents, and SQLite database models
- `frontend/`: Streamlit dashboard for monitoring and management
- `ansible/`: Mock Ansible playbooks for remediation tasks
- `data/`: SQLite database file and mock data
- `docs/`: Additional documentation

## Setup Instructions (Windows)

1. Ensure Python 3.13 is installed on your Windows machine.
2. Run `install.bat` to install all required dependencies.
3. Run `start_backend.bat` to start the FastAPI server and AI agents.
4. Run `start_frontend.bat` to launch the Streamlit dashboard.

## Features
- **Continuous Monitoring**: 24/7 monitoring of Apache, Tomcat, WebSphere, and WebLogic.
- **Predictive Analytics**: Predicts potential failures 27-72 hours before they occur.
- **Autonomous Remediation**: Automatically executes Ansible playbooks to resolve issues.
- **ServiceNow Integration**: Mocks ServiceNow ticket creation and resolution for tracking.
