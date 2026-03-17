# Proactive Middleware Self-Healing Platform - Architecture Documentation

## System Overview

The Proactive Middleware Self-Healing Platform is a distributed AI-powered system designed to autonomously monitor, predict, and remediate middleware infrastructure issues. The platform operates continuously in the background, eliminating the need for manual incident ticket creation and reducing operational overhead.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Streamlit Frontend Dashboard                 │
│                      (Port 8501)                                │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP/REST
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI Backend                            │
│                      (Port 8000)                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  REST API Endpoints (23 routes)                          │  │
│  │  - Middleware Management                                 │  │
│  │  - Health Monitoring                                     │  │
│  │  - Predictions                                           │  │
│  │  - Remediation Actions                                   │  │
│  │  - ServiceNow Integration                                │  │
│  │  - Agent Logs                                            │  │
│  └──────────────────────────────────────────────────────────┘  │
└──────────────────────────┬──────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│  Multi-Agent     │ │  SQLite          │ │  Ansible         │
│  System          │ │  Database        │ │  Executor        │
│  (LangGraph)     │ │                  │ │  (Mock/Real)     │
│                  │ │  middleware_     │ │                  │
│ - Monitoring     │ │  platform.db     │ │  Playbooks:      │
│ - Prediction     │ │                  │ │  - SSL Renewal   │
│ - Remediation    │ │  Tables:         │ │  - Performance   │
│ - ServiceNow     │ │  - Instances     │ │  - Restart       │
│                  │ │  - Metrics       │ │  - Cleanup       │
│                  │ │  - Predictions   │ │  - Analysis      │
│                  │ │  - Actions       │ │  - Patching      │
│                  │ │  - Incidents     │ │  - Config Restore│
│                  │ │  - Logs          │ │                  │
└──────────────────┘ └──────────────────┘ └──────────────────┘
```

## Component Details

### 1. Frontend Layer (Streamlit)

**File**: `frontend/app.py`

The frontend provides a comprehensive user interface for monitoring and managing the platform.

**Pages**:
- **Dashboard**: Overview of all middleware health and active issues
- **Middleware**: Detailed management of middleware instances and health metrics
- **Predictions**: View AI-generated failure predictions
- **Remediation**: Track and manage remediation actions
- **Incidents**: Monitor ServiceNow incidents
- **Agent Logs**: View detailed agent activity logs
- **Settings**: Platform configuration and thresholds

**Technology**: Streamlit, Plotly, Pandas, Requests

### 2. Backend API Layer (FastAPI)

**File**: `backend/main.py`

The backend provides a RESTful API for all platform operations.

**Key Features**:
- CORS enabled for frontend communication
- Automatic middleware instance initialization
- Background health monitoring thread
- Comprehensive error handling
- Request/response validation with Pydantic

**API Routes** (23 total):
- Health check endpoints
- Middleware CRUD operations
- Health metric retrieval and analysis
- Prediction management
- Remediation action execution
- ServiceNow incident management
- Agent log retrieval
- Configuration endpoints

### 3. Data Layer (SQLite)

**File**: `backend/models.py`

SQLite database with 8 tables for persistent data storage.

**Tables**:

| Table | Purpose | Key Fields |
|-------|---------|-----------|
| `middleware_instances` | Stores middleware server information | id, name, type, host, port, status |
| `health_metrics` | Historical health data | middleware_id, cpu_usage, memory_usage, disk_usage, response_time_ms |
| `predictions` | AI-generated failure predictions | middleware_id, issue_type, severity, confidence_score, predicted_time_hours |
| `remediation_actions` | Scheduled remediation tasks | prediction_id, action_type, playbook_name, status |
| `servicenow_incidents` | Incident tracking | ticket_id, middleware_id, title, severity, status |
| `configurations` | Middleware-specific configurations | middleware_id, config_key, config_value |
| `agent_logs` | Agent activity logs | agent_name, action, status, details |

**Database Operations**:
- Connection pooling with `sqlite3.Row` factory
- Transaction management with commit/rollback
- Parameterized queries to prevent SQL injection
- Automatic timestamp tracking

### 4. Monitoring Engine

**File**: `backend/monitoring.py`

Continuously monitors middleware health and collects metrics.

**Key Functions**:
- `perform_health_check()`: Executes health check on a middleware instance
- `_generate_metrics()`: Generates realistic health metrics
- `_determine_health_status()`: Evaluates overall health based on metrics
- `check_all_middleware()`: Performs health checks on all instances
- `get_health_summary()`: Provides aggregated health overview
- `analyze_trends()`: Analyzes metric trends over time

**Metrics Collected**:
- CPU Usage (%)
- Memory Usage (%)
- Disk Usage (%)
- Request Count
- Error Count
- Response Time (ms)
- SSL Certificate Expiry (days)

**Health Status Levels**:
- **Healthy**: All metrics within normal ranges
- **Degraded**: Minor issues detected
- **Warning**: Multiple issues or high-risk metrics
- **Critical**: Severe issues requiring immediate attention

### 5. Multi-Agent System (LangGraph)

**File**: `backend/agents.py`

Implements a multi-agent system for autonomous decision-making and remediation.

**Agents**:

#### Monitoring Agent
- Continuously monitors middleware health
- Detects issues from metrics
- Logs monitoring activities
- Generates health reports

#### Prediction Agent
- Analyzes metric trends
- Predicts potential failures 27-72 hours in advance
- Calculates confidence scores
- Identifies issue types and severity

#### Remediation Agent
- Plans remediation actions based on predictions
- Selects appropriate Ansible playbooks
- Schedules remediation execution
- Updates prediction status

#### ServiceNow Agent
- Creates incidents for critical predictions
- Tracks incident status
- Resolves incidents when remediation completes
- Maintains audit trail

**Agent Orchestrator**:
- Coordinates execution of all agents
- Manages agent status and logs
- Provides unified interface for agent operations

### 6. Ansible Integration

**File**: `backend/ansible_executor.py`

Executes remediation playbooks for automated issue resolution.

**Modes**:
- **Mock Mode** (Default): Simulates playbook execution for testing
- **Real Mode**: Executes actual Ansible playbooks on target systems

**Playbooks**:

| Playbook | Purpose | Actions |
|----------|---------|---------|
| `renew_ssl_certificate.yml` | Renews expiring SSL certificates | Generate key, CSR, certificate; restart service |
| `optimize_performance.yml` | Optimizes middleware performance | Adjust thread pools, enable caching, compression |
| `restart_service.yml` | Safely restarts services | Stop, clear logs, start, health check |
| `cleanup_logs.yml` | Frees disk space | Compress old logs, delete very old logs, rotate |
| `analyze_logs.yml` | Analyzes logs for errors | Count errors, identify patterns, generate report |
| `apply_security_patch.yml` | Applies security updates | Backup, update packages, verify, restart |
| `restore_configuration.yml` | Restores baseline configuration | Backup current, restore baseline, validate |

**Playbook Manager**:
- Manages playbook execution queue
- Tracks execution status and results
- Provides playbook inventory
- Handles error recovery

### 7. Configuration Management

**File**: `backend/config.py`

Centralized configuration for the entire platform.

**Configuration Categories**:

**Database**:
- `DATABASE_PATH`: SQLite database location

**API**:
- `API_HOST`: FastAPI server host
- `API_PORT`: FastAPI server port
- `API_TITLE`: API title
- `API_VERSION`: API version

**Monitoring**:
- `HEALTH_CHECK_INTERVAL_SECONDS`: How often to check health
- `PREDICTION_CHECK_INTERVAL_SECONDS`: How often to check predictions
- `REMEDIATION_CHECK_INTERVAL_SECONDS`: How often to check remediation

**Thresholds**:
- `CPU_THRESHOLD`: CPU alert threshold (%)
- `MEMORY_THRESHOLD`: Memory alert threshold (%)
- `DISK_THRESHOLD`: Disk alert threshold (%)
- `ERROR_RATE_THRESHOLD`: Error rate alert threshold (%)
- `RESPONSE_TIME_THRESHOLD_MS`: Response time alert threshold (ms)
- `SSL_CERT_EXPIRY_THRESHOLD_DAYS`: SSL cert expiry alert threshold (days)

**LLM/AI**:
- `OPENAI_API_KEY`: API key for LLM
- `LLM_MODEL`: LLM model selection
- `LLM_TEMPERATURE`: LLM temperature setting

**Ansible**:
- `ANSIBLE_PLAYBOOKS_PATH`: Path to playbooks
- `ANSIBLE_INVENTORY_PATH`: Path to inventory
- `ANSIBLE_MOCK_EXECUTION`: Enable/disable mock mode

**ServiceNow**:
- `SERVICENOW_MOCK_MODE`: Enable/disable mock mode
- `SERVICENOW_INSTANCE`: ServiceNow instance name
- `SERVICENOW_API_USER`: API user
- `SERVICENOW_API_PASSWORD`: API password

## Data Flow

### Health Monitoring Flow

```
1. FastAPI Backend (startup)
   ↓
2. Initialize Database & Middleware Instances
   ↓
3. Start Background Monitoring Thread
   ↓
4. Monitoring Agent (every 60 seconds)
   ├─ Check each middleware instance
   ├─ Collect metrics
   ├─ Store in database
   └─ Detect issues
   ↓
5. Prediction Agent (every 300 seconds)
   ├─ Analyze metric trends
   ├─ Predict failures
   ├─ Calculate confidence
   └─ Create predictions
   ↓
6. Remediation Agent (every 120 seconds)
   ├─ Review pending predictions
   ├─ Plan remediation
   ├─ Create actions
   └─ Schedule execution
   ↓
7. ServiceNow Agent (every 300 seconds)
   ├─ Create incidents for critical predictions
   ├─ Track incident status
   └─ Resolve when remediation completes
```

### Remediation Execution Flow

```
1. Remediation Action Created
   ↓
2. Ansible Executor Receives Action
   ├─ Check if mock or real mode
   ├─ Prepare playbook parameters
   └─ Execute playbook
   ↓
3. Playbook Execution
   ├─ Perform remediation steps
   ├─ Collect results
   └─ Return status
   ↓
4. Update Action Status
   ├─ Mark as success/failed
   ├─ Store result details
   └─ Update prediction status
   ↓
5. ServiceNow Agent
   ├─ Detect remediation completion
   ├─ Resolve related incident
   └─ Log resolution
```

## Deployment Architecture

### Windows Standalone Deployment

```
Windows Machine
├─ Python 3.13 Installation
├─ middleware-self-healing/ (Project Directory)
│  ├─ backend/
│  │  ├─ main.py (FastAPI App)
│  │  ├─ models.py (Database)
│  │  ├─ monitoring.py (Health Monitoring)
│  │  ├─ agents.py (Multi-Agent System)
│  │  ├─ ansible_executor.py (Playbook Execution)
│  │  └─ config.py (Configuration)
│  ├─ frontend/
│  │  └─ app.py (Streamlit Dashboard)
│  ├─ ansible/
│  │  ├─ playbooks/ (Ansible Playbooks)
│  │  └─ inventory.ini (Ansible Inventory)
│  ├─ data/
│  │  └─ middleware_platform.db (SQLite Database)
│  ├─ logs/ (Application Logs)
│  ├─ requirements.txt (Python Dependencies)
│  ├─ install.bat (Installation Script)
│  ├─ start_backend.bat (Backend Startup)
│  └─ start_frontend.bat (Frontend Startup)
└─ Browser (Access Dashboard at http://localhost:8501)
```

## Scalability Considerations

### Current Limitations
- Single-threaded monitoring (sequential health checks)
- SQLite database (suitable for ~10,000 records)
- In-memory prediction engine
- Mock Ansible execution

### Scaling Strategies
- **Horizontal Scaling**: Deploy multiple backend instances with load balancer
- **Database Scaling**: Migrate to PostgreSQL or MySQL for larger deployments
- **Agent Scaling**: Implement distributed agent system with message queue
- **Caching**: Add Redis for frequently accessed data
- **Async Processing**: Implement async tasks with Celery

## Security Architecture

### Current Security Features
- CORS enabled for frontend-backend communication
- Parameterized SQL queries (SQL injection prevention)
- Input validation with Pydantic
- Environment variable support for sensitive data
- Mock mode for safe testing

### Production Security Recommendations
- Use HTTPS for all API communications
- Implement API authentication (JWT tokens)
- Encrypt sensitive data in database
- Use secrets management for credentials
- Implement audit logging
- Add rate limiting and DDoS protection
- Regular security updates for dependencies

## Performance Characteristics

### Resource Usage
- **Backend Memory**: 100-150 MB
- **Frontend Memory**: 200-300 MB
- **Database Size**: ~1 MB per 1000 records
- **CPU Usage**: <5% at rest, <20% during monitoring

### Throughput
- **Health Checks**: ~10 instances/second
- **Predictions**: ~5 predictions/second
- **API Requests**: ~100 requests/second
- **Database Queries**: ~1000 queries/minute

## Monitoring and Observability

### Built-in Monitoring
- Agent logs for all operations
- Health metrics collection
- Performance trend analysis
- Incident tracking

### Observability Enhancements
- Structured logging with JSON format
- Distributed tracing support
- Metrics export (Prometheus format)
- Custom dashboards and alerts

## Future Enhancements

1. **Machine Learning**: Implement ML models for better predictions
2. **Multi-Cloud Support**: Extend to AWS, Azure, GCP
3. **Advanced Analytics**: Add data warehouse and BI tools
4. **Mobile App**: Native mobile application for monitoring
5. **Webhook Integration**: Real-time notifications via webhooks
6. **Custom Policies**: User-defined remediation policies
7. **Cost Optimization**: Track and optimize infrastructure costs
8. **Compliance Reporting**: Automated compliance and audit reports
