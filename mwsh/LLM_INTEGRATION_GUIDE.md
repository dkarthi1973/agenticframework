# LLM Integration Guide - Proactive Middleware Self-Healing Platform

## Overview

The Proactive Middleware Self-Healing Platform now includes **real LLM integration using Copilot SDK (gpt-4.1-mini)** for intelligent analysis, prediction enhancement, remediation planning, validation, and documentation generation.

---

## Architecture

### LLM Components

```
┌─────────────────────────────────────────────────────────────────┐
│                    LLM Service Layer                             │
│                  (llm_service.py)                                │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ • Copilot SDK Integration (gpt-4.1-mini)                │   │
│  │ • Prompt Engineering & Management                        │   │
│  │ • Fallback Logic (Rule-based)                            │   │
│  │ • Error Handling & Logging                               │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ▲
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│  Ticket Analyzer │ │ Prediction Agent │ │ Remediation Agent│
│  (ticket_       │ │ (agents_enhanced)│ │ (agents_enhanced)│
│   analyzer.py)  │ │                  │ │                  │
└──────────────────┘ └──────────────────┘ └──────────────────┘
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│ Remediation      │ │ Documentation    │ │ ServiceNow Agent │
│ Validator        │ │ Generator        │ │ (agents_enhanced)│
│ (remediation_    │ │ (documentation_  │ │                  │
│  validator.py)   │ │  generator.py)   │ │                  │
└──────────────────┘ └──────────────────┘ └──────────────────┘
```

---

## End-to-End Flow with LLM

### Stage 1: Ticket Creation & LLM Analysis

```
USER CREATES TICKET
    ↓
INPUT:
├─ Title: "SSL Certificate Expiring Soon"
├─ Description: "SSL cert for Apache-Prod-1 expires on 2024-04-15"
├─ Middleware: Apache
└─ Severity: High
    ↓
LLM ANALYSIS (Copilot SDK - gpt-4.1-mini)
    ├─ Prompt: Analyze middleware incident
    ├─ LLM Response:
    │  {
    │    "issue_category": "SSL",
    │    "root_cause": "Certificate expiry",
    │    "risk_level": "High",
    │    "recommended_action": "renew_ssl_certificate",
    │    "urgency": "Immediate",
    │    "confidence": 0.99
    │  }
    └─ Fallback: Rule-based analysis if LLM unavailable
    ↓
OUTPUT:
├─ Issue Classification
├─ Root Cause Analysis
├─ Risk Assessment
├─ Recommended Actions
└─ Confidence Score
```

**Module**: `ticket_analyzer.py`  
**API Endpoint**: `POST /api/tickets/analyze`

---

### Stage 2: Prediction & AI Forecasting

```
MONITORING AGENT DETECTS METRICS
    ↓
COLLECT METRICS:
├─ CPU Usage: 75%
├─ Memory Usage: 82%
├─ Disk Usage: 88%
├─ SSL Cert Expiry: 5 days
├─ Error Rate: 2.5%
└─ Response Time: 250ms
    ↓
RULE-BASED PREDICTION
    ├─ Analyze trends (comparing latest vs previous)
    ├─ Generate initial predictions
    └─ Calculate confidence scores
    ↓
LLM ENHANCEMENT (Copilot SDK)
    ├─ Prompt: Enhance prediction with LLM analysis
    ├─ Input: Metrics trends + historical data
    ├─ LLM Response:
    │  {
    │    "enhanced_confidence": 0.92,
    │    "refined_time_to_failure_hours": 28,
    │    "trend_analysis": "Exponential growth pattern detected",
    │    "related_issues": ["high_memory_usage"],
    │    "prevention_strategies": ["Implement caching", "Optimize queries"],
    │    "optimal_remediation_window": "Next 2 hours",
    │    "risk_factors": ["Peak load approaching", "Memory leak suspected"],
    │    "success_probability": 0.85
    │  }
    └─ Fallback: Use rule-based confidence
    ↓
OUTPUT:
├─ Enhanced Predictions
├─ Improved Confidence Scores
├─ Trend Analysis
├─ Risk Factors
└─ Prevention Strategies
```

**Module**: `agents_enhanced.py` - `PredictionAgent`  
**API Endpoint**: `GET /api/predictions`

---

### Stage 3: Remediation Planning

```
PENDING PREDICTIONS IDENTIFIED
    ↓
RULE-BASED ACTION MAPPING
    ├─ SSL expiry → renew_ssl_certificate.yml
    ├─ High CPU → optimize_performance.yml
    ├─ High Memory → restart_service.yml
    ├─ Disk critical → cleanup_logs.yml
    ├─ High error rate → analyze_logs.yml
    └─ Slow response → optimize_performance.yml
    ↓
LLM PLANNING (Copilot SDK)
    ├─ Prompt: Create intelligent remediation plan
    ├─ Input: Prediction + Available playbooks
    ├─ LLM Response:
    │  {
    │    "selected_playbook": "renew_ssl_certificate.yml",
    │    "execution_timing": "Immediately (before cert expires)",
    │    "parameters": {
    │      "middleware_id": 1,
    │      "cert_provider": "Let's Encrypt",
    │      "backup_existing": true
    │    },
    │    "rollback_plan": "Restore from backup if renewal fails",
    │    "success_probability": 0.95,
    │    "risk_level": "Low",
    │    "estimated_duration_minutes": 5,
    │    "preconditions": ["DNS accessible", "Firewall allows renewal"],
    │    "postconditions": ["New cert installed", "Service restarted"],
    │    "monitoring_metrics": ["ssl_cert_validity", "service_status"]
    │  }
    └─ Fallback: Use basic action plan
    ↓
OUTPUT:
├─ Selected Playbook
├─ Execution Timing
├─ Parameters
├─ Rollback Plan
├─ Success Probability
└─ Monitoring Metrics
```

**Module**: `agents_enhanced.py` - `RemediationAgent`  
**API Endpoint**: `POST /api/agents/execute-all`

---

### Stage 4: Execution & Monitoring

```
REMEDIATION ACTION CREATED
    ↓
ANSIBLE PLAYBOOK EXECUTION
    ├─ Mock Mode (for testing):
    │  └─ Simulates playbook execution
    └─ Real Mode (production):
       └─ Executes actual Ansible playbook
    ↓
CAPTURE EXECUTION LOGS
    ├─ Pre-execution metrics
    ├─ Playbook output
    ├─ Post-execution metrics
    └─ Execution duration
    ↓
OUTPUT:
├─ Execution Status
├─ Logs
├─ Metrics Changes
└─ Duration
```

**Module**: `ansible_executor.py`

---

### Stage 5: Validation & LLM Assessment

```
REMEDIATION EXECUTION COMPLETED
    ↓
COLLECT VALIDATION DATA:
├─ Execution Logs
├─ Pre-execution Metrics
└─ Post-execution Metrics
    ↓
RULE-BASED VALIDATION
    ├─ Compare metrics (before vs after)
    ├─ Calculate improvements
    ├─ Identify degradations
    └─ Determine overall status
    ↓
LLM VALIDATION (Copilot SDK)
    ├─ Prompt: Validate remediation success
    ├─ Input: Execution logs + Metrics comparison
    ├─ LLM Response:
    │  {
    │    "remediation_successful": true,
    │    "issue_resolved": true,
    │    "service_health": "Healthy",
    │    "confidence": 0.98,
    │    "validation_details": "New cert installed, service restarted successfully",
    │    "metrics_improvement": {
    │      "ssl_cert_validity": "365 days",
    │      "service_status": "Running"
    │    },
    │    "rollback_needed": false,
    │    "next_steps": ["Monitor for 24 hours", "Update documentation"]
    │  }
    └─ Fallback: Use rule-based validation
    ↓
OUTPUT:
├─ Success Status
├─ Issue Resolution Status
├─ Service Health
├─ Confidence Score
├─ Validation Details
└─ Next Steps
```

**Module**: `remediation_validator.py`  
**API Endpoint**: `POST /api/remediation/validate/{action_id}`

---

### Stage 6: Documentation & Knowledge Base

```
REMEDIATION VALIDATED & SUCCESSFUL
    ↓
LLM DOCUMENTATION GENERATION (Copilot SDK)
    ├─ Prompt: Generate resolution documentation
    ├─ Input: Ticket + Remediation history + Validation
    ├─ LLM Response:
    │  {
    │    "resolution_summary": "SSL certificate renewed successfully",
    │    "root_cause_analysis": "Certificate was approaching expiry",
    │    "remediation_steps": [
    │      "1. Validated current certificate",
    │      "2. Generated new certificate request",
    │      "3. Installed new certificate",
    │      "4. Restarted Apache service"
    │    ],
    │    "resolution_time_minutes": 5,
    │    "time_saved_vs_manual": "40 minutes",
    │    "knowledge_base_entry": "SSL Certificate Auto-Renewal Process",
    │    "patterns_identified": ["Certificate expiry pattern", "Seasonal peaks"],
    │    "prevention_recommendations": [
    │      "Implement certificate monitoring",
    │      "Set up automated renewal",
    │      "Create calendar reminders"
    │    ],
    │    "lessons_learned": [
    │      "Proactive renewal prevents outages",
    │      "Automation reduces manual effort"
    │    ]
    │  }
    └─ Fallback: Use template-based documentation
    ↓
CREATE KNOWLEDGE BASE ENTRY
    ├─ Title: SSL Certificate Auto-Renewal Process
    ├─ Category: SSL/Certificates
    ├─ Content: Full resolution details
    ├─ Tags: ssl, apache, automation, certificate
    └─ Searchable: Yes
    ↓
GENERATE NOTIFICATIONS
    ├─ Email Summary
    ├─ Slack Message
    ├─ Teams Message
    └─ KB Update Notification
    ↓
OUTPUT:
├─ Resolution Document
├─ KB Entry
├─ Team Notifications
└─ Prevention Recommendations
```

**Module**: `documentation_generator.py`  
**API Endpoint**: `POST /api/documentation/generate/{ticket_id}`

---

### Stage 7: Learning & Continuous Improvement

```
HISTORICAL INCIDENTS ACCUMULATED
    ↓
LLM PATTERN ANALYSIS (Copilot SDK)
    ├─ Prompt: Analyze historical incidents for patterns
    ├─ Input: Last 30 days of incidents
    ├─ LLM Response:
    │  {
    │    "common_issues": ["SSL expiry", "High CPU", "Disk full"],
    │    "issue_frequency": {
    │      "SSL expiry": "5 times",
    │      "High CPU": "8 times",
    │      "Disk full": "3 times"
    │    },
    │    "seasonal_patterns": "CPU issues spike during business hours",
    │    "root_cause_patterns": [
    │      "Lack of proactive monitoring",
    │      "Resource exhaustion",
    │      "Configuration drift"
    │    ],
    │    "effective_remediations": [
    │      "Automated certificate renewal",
    │      "Performance optimization",
    │      "Log cleanup automation"
    │    ],
    │    "prevention_strategies": [
    │      "Implement predictive monitoring",
    │      "Auto-scaling policies",
    │      "Automated maintenance windows"
    │    ],
    │    "prediction_improvements": "Add seasonal factors to prediction model",
    │    "model_updates": [
    │      "Increase SSL expiry detection sensitivity",
    │      "Add business hour weighting",
    │      "Implement trend acceleration detection"
    │    ]
    │  }
    └─ Fallback: Use statistical analysis
    ↓
OUTPUT:
├─ Common Issues
├─ Patterns Identified
├─ Effective Strategies
├─ Prevention Recommendations
└─ Model Improvements
```

**Module**: `documentation_generator.py` - `generate_learning_report()`  
**API Endpoint**: `GET /api/analytics/learning-report`

---

## LLM Service API

### Core Methods

#### 1. `analyze_ticket(ticket_data: Dict) -> Dict`
Analyzes a ticket for intelligent classification and insights.

**Input**:
```python
{
    "title": "SSL Certificate Expiring Soon",
    "description": "SSL cert expires in 5 days",
    "middleware_type": "Apache",
    "severity": "high"
}
```

**Output**:
```python
{
    "issue_category": "SSL",
    "root_cause": "Certificate expiry",
    "risk_level": "High",
    "affected_components": ["Apache"],
    "recommended_action": "renew_ssl_certificate",
    "urgency": "Immediate",
    "impact_assessment": "Service interruption if not renewed",
    "confidence": 0.99,
    "llm_powered": True
}
```

---

#### 2. `enhance_prediction(prediction_data: Dict, historical_metrics: List) -> Dict`
Enhances predictions with LLM analysis of trends.

**Input**:
```python
prediction_data = {
    "issue_type": "ssl_certificate_expiry",
    "severity": "critical",
    "confidence_score": 0.99,
    "predicted_time_hours": 120,
    "description": "SSL certificate expiring in 5 days"
}
historical_metrics = [
    {"cpu_usage": 75, "memory_usage": 82, ...},
    {"cpu_usage": 72, "memory_usage": 80, ...}
]
```

**Output**:
```python
{
    "enhanced_confidence": 0.95,
    "refined_time_to_failure_hours": 118,
    "trend_analysis": "Stable trend, no acceleration",
    "related_issues": [],
    "prevention_strategies": ["Set up monitoring", "Auto-renewal"],
    "optimal_remediation_window": "Next 2 hours",
    "risk_factors": ["Approaching expiry"],
    "success_probability": 0.98,
    "llm_enhanced": True
}
```

---

#### 3. `plan_remediation(prediction_data: Dict, available_playbooks: List) -> Dict`
Creates intelligent remediation plans.

**Input**:
```python
prediction_data = {...}
available_playbooks = [
    "renew_ssl_certificate.yml",
    "restart_service.yml",
    "optimize_performance.yml"
]
```

**Output**:
```python
{
    "selected_playbook": "renew_ssl_certificate.yml",
    "execution_timing": "Immediately",
    "parameters": {"middleware_id": 1, "backup": True},
    "rollback_plan": "Restore from backup",
    "success_probability": 0.95,
    "risk_level": "Low",
    "estimated_duration_minutes": 5,
    "preconditions": ["DNS accessible"],
    "postconditions": ["New cert installed"],
    "monitoring_metrics": ["ssl_cert_validity"],
    "llm_planned": True
}
```

---

#### 4. `validate_remediation(remediation_data, execution_logs, pre_metrics, post_metrics) -> Dict`
Validates remediation success using LLM assessment.

**Output**:
```python
{
    "remediation_successful": True,
    "issue_resolved": True,
    "service_health": "Healthy",
    "confidence": 0.98,
    "validation_details": "Certificate renewed successfully",
    "metrics_improvement": {"ssl_validity": "365 days"},
    "rollback_needed": False,
    "next_steps": ["Monitor", "Update KB"],
    "llm_validated": True
}
```

---

#### 5. `generate_resolution_documentation(ticket_data, remediation_history, validation_result) -> Dict`
Generates comprehensive resolution documentation.

**Output**:
```python
{
    "resolution_summary": "SSL certificate renewed successfully",
    "root_cause_analysis": "Certificate approaching expiry",
    "remediation_steps": ["Validate cert", "Generate new", "Install", "Restart"],
    "resolution_time_minutes": 5,
    "time_saved_vs_manual": "40 minutes",
    "knowledge_base_entry": "SSL Certificate Auto-Renewal",
    "patterns_identified": ["Certificate expiry pattern"],
    "prevention_recommendations": ["Implement monitoring"],
    "lessons_learned": ["Proactive renewal prevents outages"],
    "llm_generated": True
}
```

---

## Configuration

### Environment Variables

```bash
# LLM Configuration
OPENAI_API_KEY=your_api_key_here
LLM_MODEL=gpt-4.1-mini
LLM_TEMPERATURE=0.7
```

### Config File (`backend/config.py`)

```python
class Config:
    # LLM Configuration
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4.1-mini")
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", 0.7))
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
```

---

## Fallback Mechanism

If LLM is unavailable, the system automatically falls back to rule-based logic:

```python
def is_available(self) -> bool:
    """Check if LLM service is available."""
    return self.client is not None

# Fallback methods:
- _fallback_ticket_analysis()
- _fallback_enhance_prediction()
- _fallback_remediation_plan()
- _fallback_validate_remediation()
- _fallback_generate_documentation()
```

---

## API Endpoints

### LLM Status
```
GET /api/llm/status
Response:
{
    "llm_available": true,
    "model": "gpt-4.1-mini",
    "temperature": 0.7,
    "status": "Active"
}
```

### Execute All Agents
```
POST /api/agents/execute-all
Response:
{
    "timestamp": "2024-03-17T10:30:00",
    "agents": {
        "monitoring": {...},
        "prediction": {...},
        "remediation": {...},
        "servicenow": {...}
    },
    "llm_integration_status": {
        "service_available": true,
        "model": "gpt-4.1-mini"
    }
}
```

### Get Agent Status
```
GET /api/agents/status
Response:
{
    "monitoring_agent": {...},
    "prediction_agent": {...},
    "remediation_agent": {...},
    "servicenow_agent": {...}
}
```

---

## Testing

### Test LLM Service
```python
from backend.llm_service import get_llm_service

llm = get_llm_service()
print(f"LLM Available: {llm.is_available()}")

# Test ticket analysis
result = llm.analyze_ticket({
    "title": "SSL Certificate Expiring",
    "description": "Expires in 5 days",
    "middleware_type": "Apache",
    "severity": "high"
})
print(result)
```

### Test Enhanced Agents
```python
from backend.agents_enhanced import AgentOrchestrator
from backend.models import Database

db = Database("data/middleware.db")
orchestrator = AgentOrchestrator(db)

# Execute all agents
results = orchestrator.execute_all_agents()
print(results)
```

---

## Performance Metrics

### LLM API Latency
- Average response time: 1-3 seconds
- Timeout: 30 seconds
- Retries: 3 attempts

### Fallback Performance
- Rule-based analysis: < 100ms
- No external dependencies
- 100% availability

---

## Best Practices

1. **Always check LLM availability** before relying on LLM features
2. **Implement proper error handling** for LLM API failures
3. **Use fallback mechanisms** for critical operations
4. **Monitor LLM API usage** to manage costs
5. **Cache LLM responses** for similar inputs
6. **Log all LLM interactions** for auditing
7. **Test with mock data** before production deployment

---

## Troubleshooting

### LLM Service Not Available
```
Error: LLM service not available
Solution: Check OPENAI_API_KEY environment variable
```

### API Rate Limiting
```
Error: Rate limit exceeded
Solution: Implement request throttling or upgrade API plan
```

### Timeout Issues
```
Error: LLM API timeout
Solution: Increase timeout or use fallback mechanism
```

---

## Future Enhancements

1. **Multi-LLM Support** - Support multiple LLM providers
2. **Fine-tuning** - Custom model fine-tuning for domain-specific tasks
3. **Caching** - Response caching for improved performance
4. **Batch Processing** - Batch LLM requests for efficiency
5. **Cost Optimization** - Intelligent model selection based on complexity
6. **Monitoring Dashboard** - LLM usage and performance metrics

---

**Version**: 1.0  
**Last Updated**: March 17, 2024  
**Status**: Production Ready
