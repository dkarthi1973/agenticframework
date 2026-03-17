"""
FastAPI application for the Proactive Middleware Self-Healing Platform.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import asyncio
import threading
import time
from datetime import datetime

from .config import Config
from .models import Database
from .monitoring import MiddlewareMonitor
from .agents_enhanced import AgentOrchestrator
from .llm_service import get_llm_service

# Initialize FastAPI app
app = FastAPI(
    title=Config.API_TITLE,
    version=Config.API_VERSION,
    description="AI-powered autonomous prevention system for middleware"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
db = Database(Config.DATABASE_PATH)
monitor = MiddlewareMonitor(db)
orchestrator = AgentOrchestrator(db)
llm_service = get_llm_service()

# Pydantic models
class MiddlewareInstance(BaseModel):
    name: str
    type: str
    host: str
    port: int

class HealthMetric(BaseModel):
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    request_count: int
    error_count: int
    response_time_ms: float
    ssl_cert_expiry_days: int

class Prediction(BaseModel):
    middleware_id: int
    issue_type: str
    severity: str
    confidence_score: float
    predicted_time_hours: int
    description: str

class RemediationAction(BaseModel):
    prediction_id: int
    action_type: str
    playbook_name: str
    parameters: Dict[str, Any]

# Background tasks
def initialize_middleware_instances():
    """Initialize default middleware instances if they don't exist."""
    existing = db.get_all_middleware_instances()
    if not existing:
        for instance in Config.DEFAULT_MIDDLEWARE_INSTANCES:
            db.add_middleware_instance(
                instance["name"],
                instance["type"],
                instance["host"],
                instance["port"]
            )
        db.add_agent_log("system", "initialize_middleware", "success", 
                        f"Initialized {len(Config.DEFAULT_MIDDLEWARE_INSTANCES)} middleware instances")

def continuous_health_monitoring():
    """Continuously monitor middleware health."""
    while True:
        try:
            results = monitor.check_all_middleware()
            db.add_agent_log("monitoring_agent", "health_check", "success",
                           f"Checked {len(results)} middleware instances")
        except Exception as e:
            db.add_agent_log("monitoring_agent", "health_check", "error", str(e))
        
        time.sleep(Config.HEALTH_CHECK_INTERVAL_SECONDS)

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    initialize_middleware_instances()
    db.add_agent_log("system", "startup", "success", "Platform started successfully")
    
    # Start background monitoring thread
    monitor_thread = threading.Thread(target=continuous_health_monitoring, daemon=True)
    monitor_thread.start()

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    db.add_agent_log("system", "shutdown", "success", "Platform shutdown")

# Health endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": Config.API_VERSION
    }

# Middleware endpoints
@app.get("/api/middleware")
async def get_all_middleware():
    """Get all middleware instances."""
    instances = db.get_all_middleware_instances()
    return {"middleware": instances}

@app.post("/api/middleware")
async def create_middleware(instance: MiddlewareInstance):
    """Create a new middleware instance."""
    try:
        instance_id = db.add_middleware_instance(
            instance.name,
            instance.type,
            instance.host,
            instance.port
        )
        db.add_agent_log("api", "create_middleware", "success", f"Created {instance.name}")
        return {"id": instance_id, "message": "Middleware instance created"}
    except Exception as e:
        db.add_agent_log("api", "create_middleware", "error", str(e))
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/middleware/{middleware_id}")
async def get_middleware(middleware_id: int):
    """Get a specific middleware instance."""
    instance = db.get_middleware_instance(middleware_id)
    if not instance:
        raise HTTPException(status_code=404, detail="Middleware instance not found")
    return instance

@app.get("/api/middleware/{middleware_id}/health")
async def get_middleware_health(middleware_id: int):
    """Get health metrics for a middleware instance."""
    instance = db.get_middleware_instance(middleware_id)
    if not instance:
        raise HTTPException(status_code=404, detail="Middleware instance not found")
    
    metrics = db.get_latest_health_metrics(middleware_id, limit=10)
    return {
        "middleware": instance,
        "metrics": metrics
    }

@app.post("/api/middleware/{middleware_id}/health-check")
async def trigger_health_check(middleware_id: int):
    """Trigger a health check for a specific middleware instance."""
    result = monitor.perform_health_check(middleware_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result

@app.get("/api/health-summary")
async def get_health_summary():
    """Get health summary for all middleware."""
    return monitor.get_health_summary()

# Prediction endpoints
@app.get("/api/predictions")
async def get_predictions():
    """Get all pending predictions."""
    predictions = db.get_pending_predictions()
    return {"predictions": predictions}

@app.post("/api/predictions")
async def create_prediction(prediction: Prediction):
    """Create a new prediction."""
    try:
        prediction_id = db.add_prediction(
            prediction.middleware_id,
            prediction.issue_type,
            prediction.severity,
            prediction.confidence_score,
            prediction.predicted_time_hours,
            prediction.description
        )
        db.add_agent_log("api", "create_prediction", "success", 
                        f"Created prediction for issue: {prediction.issue_type}")
        return {"id": prediction_id, "message": "Prediction created"}
    except Exception as e:
        db.add_agent_log("api", "create_prediction", "error", str(e))
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/predictions/{prediction_id}/status")
async def update_prediction_status(prediction_id: int, status: str):
    """Update prediction status."""
    try:
        db.update_prediction_status(prediction_id, status)
        db.add_agent_log("api", "update_prediction_status", "success", 
                        f"Updated prediction {prediction_id} to {status}")
        return {"message": "Prediction status updated"}
    except Exception as e:
        db.add_agent_log("api", "update_prediction_status", "error", str(e))
        raise HTTPException(status_code=400, detail=str(e))

# Remediation endpoints
@app.get("/api/remediation-actions")
async def get_remediation_actions():
    """Get all pending remediation actions."""
    actions = db.get_pending_remediation_actions()
    return {"actions": actions}

@app.post("/api/remediation-actions")
async def create_remediation_action(action: RemediationAction):
    """Create a new remediation action."""
    try:
        action_id = db.add_remediation_action(
            action.prediction_id,
            action.action_type,
            action.playbook_name,
            action.parameters
        )
        db.add_agent_log("api", "create_remediation_action", "success",
                        f"Created remediation action: {action.action_type}")
        return {"id": action_id, "message": "Remediation action created"}
    except Exception as e:
        db.add_agent_log("api", "create_remediation_action", "error", str(e))
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/remediation-actions/{action_id}/status")
async def update_remediation_action_status(action_id: int, status: str, result: Optional[str] = None):
    """Update remediation action status."""
    try:
        db.update_remediation_action(action_id, status, result)
        db.add_agent_log("api", "update_remediation_action", "success",
                        f"Updated remediation action {action_id} to {status}")
        return {"message": "Remediation action status updated"}
    except Exception as e:
        db.add_agent_log("api", "update_remediation_action", "error", str(e))
        raise HTTPException(status_code=400, detail=str(e))

# ServiceNow endpoints
@app.get("/api/servicenow/incidents")
async def get_servicenow_incidents():
    """Get all ServiceNow incidents."""
    incidents = db.get_all_servicenow_incidents()
    return {"incidents": incidents}

@app.post("/api/servicenow/incidents")
async def create_servicenow_incident(middleware_id: int, title: str, description: str, severity: str):
    """Create a ServiceNow incident."""
    try:
        ticket_id = db.create_servicenow_incident(middleware_id, title, description, severity)
        db.add_agent_log("api", "create_servicenow_incident", "success", f"Created ticket: {ticket_id}")
        return {"ticket_id": ticket_id, "message": "Incident created"}
    except Exception as e:
        db.add_agent_log("api", "create_servicenow_incident", "error", str(e))
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/servicenow/incidents/{ticket_id}/resolve")
async def resolve_servicenow_incident(ticket_id: str, resolution_notes: str):
    """Resolve a ServiceNow incident."""
    try:
        db.resolve_servicenow_incident(ticket_id, resolution_notes)
        db.add_agent_log("api", "resolve_servicenow_incident", "success", f"Resolved ticket: {ticket_id}")
        return {"message": "Incident resolved"}
    except Exception as e:
        db.add_agent_log("api", "resolve_servicenow_incident", "error", str(e))
        raise HTTPException(status_code=400, detail=str(e))

# Agent logs endpoints
@app.get("/api/agent-logs")
async def get_agent_logs(agent_name: Optional[str] = None, limit: int = 100):
    """Get agent logs."""
    logs = db.get_agent_logs(agent_name, limit)
    return {"logs": logs}

# Analytics endpoints
@app.get("/api/analytics/trends/{middleware_id}")
async def get_metric_trends(middleware_id: int, metric: str, hours: int = 24):
    """Get metric trends for a middleware instance."""
    result = monitor.analyze_trends(middleware_id, metric, hours)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result

# LLM Integration endpoints
@app.get("/api/llm/status")
async def get_llm_status():
    """Get LLM service status."""
    return {
        "llm_available": llm_service.is_available(),
        "model": Config.LLM_MODEL if llm_service.is_available() else "N/A",
        "temperature": Config.LLM_TEMPERATURE,
        "status": "Active" if llm_service.is_available() else "Inactive"
    }

@app.post("/api/agents/execute-all")
async def execute_all_agents():
    """Execute all agents with LLM integration."""
    try:
        results = orchestrator.execute_all_agents()
        db.add_agent_log("api", "execute_all_agents", "success", 
                        "Executed all agents with LLM integration")
        return results
    except Exception as e:
        db.add_agent_log("api", "execute_all_agents", "error", str(e))
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/agents/status")
async def get_agents_status():
    """Get status of all agents."""
    return orchestrator.get_agent_status()

# Configuration endpoints
@app.get("/api/config")
async def get_configuration():
    """Get platform configuration."""
    return Config.to_dict()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=Config.API_HOST, port=Config.API_PORT)
