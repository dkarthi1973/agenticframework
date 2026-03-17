"""
Enhanced LangGraph-based multi-agent system with LLM integration.
Agents: Monitoring, Prediction (LLM-enhanced), Remediation (LLM-planned), and ServiceNow Integration.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json
import random
from .models import Database
from .config import Config
from .llm_service import get_llm_service


class BaseAgent:
    """Base agent class."""
    
    def __init__(self, name: str, db: Database):
        self.name = name
        self.db = db
        self.config = Config
        self.llm_service = get_llm_service()
    
    def log_action(self, action: str, status: str, details: str = None):
        """Log agent action."""
        self.db.add_agent_log(self.name, action, status, details)


class MonitoringAgent(BaseAgent):
    """Agent responsible for continuous health monitoring."""
    
    def __init__(self, db: Database):
        super().__init__("monitoring_agent", db)
    
    def execute(self) -> Dict[str, Any]:
        """Execute monitoring tasks."""
        try:
            instances = self.db.get_all_middleware_instances()
            
            results = {
                "total_instances": len(instances),
                "checks_performed": 0,
                "issues_detected": 0,
                "details": []
            }
            
            for instance in instances:
                metrics = self.db.get_latest_health_metrics(instance["id"], limit=1)
                
                if metrics:
                    metric = metrics[0]
                    results["checks_performed"] += 1
                    
                    # Check for issues
                    issues = self._detect_issues(instance, metric)
                    if issues:
                        results["issues_detected"] += len(issues)
                        results["details"].append({
                            "middleware": instance["name"],
                            "issues": issues
                        })
            
            self.log_action("health_monitoring", "success", 
                          f"Monitored {results['checks_performed']} instances, "
                          f"detected {results['issues_detected']} issues")
            
            return results
        
        except Exception as e:
            self.log_action("health_monitoring", "error", str(e))
            return {"error": str(e)}
    
    def _detect_issues(self, instance: Dict[str, Any], metric: Dict[str, Any]) -> List[str]:
        """Detect issues from metrics."""
        issues = []
        
        if metric.get("cpu_usage", 0) > self.config.CPU_THRESHOLD:
            issues.append(f"High CPU usage: {metric['cpu_usage']}%")
        
        if metric.get("memory_usage", 0) > self.config.MEMORY_THRESHOLD:
            issues.append(f"High memory usage: {metric['memory_usage']}%")
        
        if metric.get("disk_usage", 0) > self.config.DISK_THRESHOLD:
            issues.append(f"High disk usage: {metric['disk_usage']}%")
        
        if metric.get("ssl_cert_expiry_days", 365) < self.config.SSL_CERT_EXPIRY_THRESHOLD_DAYS:
            issues.append(f"SSL certificate expiring in {metric['ssl_cert_expiry_days']} days")
        
        if metric.get("request_count", 0) > 0:
            error_rate = (metric.get("error_count", 0) / metric["request_count"]) * 100
            if error_rate > self.config.ERROR_RATE_THRESHOLD:
                issues.append(f"High error rate: {error_rate:.2f}%")
        
        if metric.get("response_time_ms", 0) > self.config.RESPONSE_TIME_THRESHOLD_MS:
            issues.append(f"Slow response time: {metric['response_time_ms']}ms")
        
        return issues


class PredictionAgent(BaseAgent):
    """Agent responsible for predicting failures with LLM enhancement."""
    
    def __init__(self, db: Database):
        super().__init__("prediction_agent", db)
    
    def execute(self) -> Dict[str, Any]:
        """Execute prediction tasks with LLM enhancement."""
        try:
            instances = self.db.get_all_middleware_instances()
            
            results = {
                "total_instances": len(instances),
                "predictions_made": 0,
                "llm_enhanced_predictions": 0,
                "predictions": []
            }
            
            for instance in instances:
                # Get recent metrics
                metrics = self.db.get_latest_health_metrics(instance["id"], limit=10)
                
                if len(metrics) >= 2:
                    # Analyze trends and make predictions
                    predictions = self._analyze_and_predict(instance, metrics)
                    
                    for prediction in predictions:
                        # Enhance prediction with LLM if available
                        if self.llm_service.is_available():
                            try:
                                enhanced = self.llm_service.enhance_prediction(prediction, metrics)
                                prediction = enhanced
                                results["llm_enhanced_predictions"] += 1
                                self.log_action("prediction_enhancement", "success",
                                              f"Enhanced prediction for {instance['name']}")
                            except Exception as e:
                                self.log_action("prediction_enhancement", "error", str(e))
                        
                        # Create prediction in database
                        pred_id = self.db.add_prediction(
                            instance["id"],
                            prediction["issue_type"],
                            prediction["severity"],
                            prediction["confidence_score"],
                            prediction["predicted_time_hours"],
                            prediction["description"]
                        )
                        
                        # Store LLM metadata if available
                        if prediction.get("llm_enhanced"):
                            self.db.add_agent_log(
                                "prediction_agent",
                                "llm_enhancement",
                                "success",
                                json.dumps({
                                    "prediction_id": pred_id,
                                    "enhanced_confidence": prediction.get("enhanced_confidence"),
                                    "refined_time_hours": prediction.get("refined_time_to_failure_hours")
                                })
                            )
                        
                        results["predictions_made"] += 1
                        results["predictions"].append({
                            "id": pred_id,
                            "middleware": instance["name"],
                            **prediction
                        })
            
            self.log_action("prediction", "success", 
                          f"Made {results['predictions_made']} predictions, "
                          f"enhanced {results['llm_enhanced_predictions']} with LLM")
            
            return results
        
        except Exception as e:
            self.log_action("prediction", "error", str(e))
            return {"error": str(e)}
    
    def _analyze_and_predict(self, instance: Dict[str, Any], metrics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze metrics and make predictions using rule-based logic."""
        predictions = []
        
        # Sort by timestamp (most recent first)
        sorted_metrics = sorted(metrics, key=lambda x: x.get("recorded_at", ""), reverse=True)
        
        if len(sorted_metrics) < 2:
            return predictions
        
        latest = sorted_metrics[0]
        previous = sorted_metrics[1]
        
        # Check for CPU trend
        cpu_trend = latest.get("cpu_usage", 0) - previous.get("cpu_usage", 0)
        if cpu_trend > 10:  # Increasing trend
            predictions.append({
                "issue_type": "high_cpu_usage",
                "severity": "warning" if latest.get("cpu_usage", 0) < 80 else "critical",
                "confidence_score": 0.75 + (cpu_trend / 100),
                "predicted_time_hours": random.randint(12, 48),
                "description": f"CPU usage trending upward. Current: {latest.get('cpu_usage', 0)}%"
            })
        
        # Check for memory trend
        mem_trend = latest.get("memory_usage", 0) - previous.get("memory_usage", 0)
        if mem_trend > 8:
            predictions.append({
                "issue_type": "high_memory_usage",
                "severity": "warning" if latest.get("memory_usage", 0) < 85 else "critical",
                "confidence_score": 0.72 + (mem_trend / 100),
                "predicted_time_hours": random.randint(24, 72),
                "description": f"Memory usage trending upward. Current: {latest.get('memory_usage', 0)}%"
            })
        
        # Check for disk space
        if latest.get("disk_usage", 0) > 85:
            predictions.append({
                "issue_type": "disk_space_critical",
                "severity": "critical",
                "confidence_score": 0.95,
                "predicted_time_hours": random.randint(12, 36),
                "description": f"Disk space critically low: {latest.get('disk_usage', 0)}%"
            })
        
        # Check for SSL certificate expiry
        ssl_days = latest.get("ssl_cert_expiry_days", 365)
        if ssl_days < 30:
            predictions.append({
                "issue_type": "ssl_certificate_expiry",
                "severity": "critical" if ssl_days < 7 else "warning",
                "confidence_score": 0.99,
                "predicted_time_hours": ssl_days * 24,
                "description": f"SSL certificate expiring in {ssl_days} days"
            })
        
        # Check for error rate
        if latest.get("request_count", 0) > 0:
            error_rate = (latest.get("error_count", 0) / latest["request_count"]) * 100
            if error_rate > 3:
                predictions.append({
                    "issue_type": "high_error_rate",
                    "severity": "warning",
                    "confidence_score": 0.80,
                    "predicted_time_hours": random.randint(6, 24),
                    "description": f"Error rate elevated: {error_rate:.2f}%"
                })
        
        # Check for response time degradation
        response_trend = latest.get("response_time_ms", 0) - previous.get("response_time_ms", 0)
        if response_trend > 100:
            predictions.append({
                "issue_type": "slow_response_time",
                "severity": "warning",
                "confidence_score": 0.70,
                "predicted_time_hours": random.randint(12, 48),
                "description": f"Response time degrading. Current: {latest.get('response_time_ms', 0)}ms"
            })
        
        return predictions


class RemediationAgent(BaseAgent):
    """Agent responsible for executing remediation actions with LLM planning."""
    
    def __init__(self, db: Database):
        super().__init__("remediation_agent", db)
    
    def execute(self) -> Dict[str, Any]:
        """Execute remediation tasks with LLM planning."""
        try:
            # Get pending predictions
            pending_predictions = self.db.get_pending_predictions()
            
            results = {
                "total_pending": len(pending_predictions),
                "actions_created": 0,
                "llm_planned_actions": 0,
                "actions": []
            }
            
            for prediction in pending_predictions:
                # Create action plan (rule-based or LLM-enhanced)
                action_plan = self._create_action_plan(prediction)
                
                if action_plan:
                    # Enhance plan with LLM if available
                    if self.llm_service.is_available():
                        try:
                            available_playbooks = self._get_available_playbooks()
                            enhanced_plan = self.llm_service.plan_remediation(prediction, available_playbooks)
                            action_plan.update(enhanced_plan)
                            results["llm_planned_actions"] += 1
                            self.log_action("remediation_planning_enhancement", "success",
                                          f"Enhanced remediation plan for prediction {prediction['id']}")
                        except Exception as e:
                            self.log_action("remediation_planning_enhancement", "error", str(e))
                    
                    # Create remediation action
                    action_id = self.db.add_remediation_action(
                        prediction["id"],
                        action_plan["action_type"],
                        action_plan["playbook_name"],
                        action_plan.get("parameters", {})
                    )
                    
                    results["actions_created"] += 1
                    results["actions"].append({
                        "id": action_id,
                        "prediction_id": prediction["id"],
                        **action_plan
                    })
                    
                    # Update prediction status
                    self.db.update_prediction_status(prediction["id"], "remediation_scheduled")
            
            self.log_action("remediation_planning", "success",
                          f"Created {results['actions_created']} remediation actions, "
                          f"planned {results['llm_planned_actions']} with LLM")
            
            return results
        
        except Exception as e:
            self.log_action("remediation_planning", "error", str(e))
            return {"error": str(e)}
    
    def _create_action_plan(self, prediction: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create an action plan for a prediction."""
        
        issue_type = prediction.get("issue_type")
        
        action_plans = {
            "ssl_certificate_expiry": {
                "action_type": "ssl_renewal",
                "playbook_name": "renew_ssl_certificate.yml",
                "parameters": {
                    "middleware_id": prediction["middleware_id"],
                    "middleware_name": prediction.get("middleware_name"),
                    "cert_expiry_days": prediction.get("predicted_time_hours", 0) // 24
                }
            },
            "high_cpu_usage": {
                "action_type": "performance_optimization",
                "playbook_name": "optimize_performance.yml",
                "parameters": {
                    "middleware_id": prediction["middleware_id"],
                    "middleware_name": prediction.get("middleware_name"),
                    "optimization_type": "cpu"
                }
            },
            "high_memory_usage": {
                "action_type": "service_restart",
                "playbook_name": "restart_service.yml",
                "parameters": {
                    "middleware_id": prediction["middleware_id"],
                    "middleware_name": prediction.get("middleware_name"),
                    "service_type": prediction.get("middleware_type")
                }
            },
            "disk_space_critical": {
                "action_type": "disk_cleanup",
                "playbook_name": "cleanup_logs.yml",
                "parameters": {
                    "middleware_id": prediction["middleware_id"],
                    "middleware_name": prediction.get("middleware_name"),
                    "cleanup_target": "logs"
                }
            },
            "high_error_rate": {
                "action_type": "log_analysis",
                "playbook_name": "analyze_logs.yml",
                "parameters": {
                    "middleware_id": prediction["middleware_id"],
                    "middleware_name": prediction.get("middleware_name"),
                    "log_type": "error"
                }
            },
            "slow_response_time": {
                "action_type": "performance_optimization",
                "playbook_name": "optimize_performance.yml",
                "parameters": {
                    "middleware_id": prediction["middleware_id"],
                    "middleware_name": prediction.get("middleware_name"),
                    "optimization_type": "response_time"
                }
            }
        }
        
        return action_plans.get(issue_type)
    
    def _get_available_playbooks(self) -> List[str]:
        """Get list of available Ansible playbooks."""
        return [
            "renew_ssl_certificate.yml",
            "restart_service.yml",
            "optimize_performance.yml",
            "cleanup_logs.yml",
            "analyze_logs.yml",
            "apply_security_patch.yml",
            "restore_configuration.yml"
        ]


class ServiceNowAgent(BaseAgent):
    """Agent responsible for ServiceNow integration with LLM documentation."""
    
    def __init__(self, db: Database):
        super().__init__("servicenow_agent", db)
    
    def execute(self) -> Dict[str, Any]:
        """Execute ServiceNow integration tasks."""
        try:
            results = {
                "incidents_created": 0,
                "incidents_resolved": 0,
                "llm_documented": 0,
                "incidents": []
            }
            
            # Check for critical predictions that need incident creation
            pending_predictions = self.db.get_pending_predictions()
            
            for prediction in pending_predictions:
                # Create incident for critical predictions
                if prediction.get("severity") == "critical" and prediction.get("confidence_score", 0) > 0.8:
                    ticket_id = self.db.create_servicenow_incident(
                        prediction["middleware_id"],
                        f"[AI Predicted] {prediction['issue_type'].replace('_', ' ').title()}",
                        prediction.get("description", ""),
                        prediction.get("severity", "medium")
                    )
                    
                    results["incidents_created"] += 1
                    results["incidents"].append({
                        "ticket_id": ticket_id,
                        "prediction_id": prediction["id"],
                        "middleware": prediction.get("middleware_name")
                    })
            
            # Check for completed remediation actions and resolve incidents
            remediation_actions = self.db.get_pending_remediation_actions()
            
            for action in remediation_actions:
                # Simulate remediation completion
                if random.random() < 0.3:  # 30% chance of completion
                    # Find related incident
                    incidents = self.db.get_all_servicenow_incidents()
                    for incident in incidents:
                        if incident.get("status") == "open":
                            # Generate LLM-based resolution documentation
                            resolution_notes = "Automatically resolved by remediation action"
                            
                            if self.llm_service.is_available():
                                try:
                                    ticket_data = {
                                        "title": incident.get("title", ""),
                                        "description": incident.get("description", ""),
                                        "middleware_type": incident.get("middleware_type", "")
                                    }
                                    remediation_history = [action]
                                    validation_result = {"remediation_successful": True}
                                    
                                    doc = self.llm_service.generate_resolution_documentation(
                                        ticket_data, remediation_history, validation_result
                                    )
                                    resolution_notes = doc.get("resolution_summary", resolution_notes)
                                    results["llm_documented"] += 1
                                    self.log_action("resolution_documentation", "success",
                                                  f"Generated LLM documentation for ticket {incident['ticket_id']}")
                                except Exception as e:
                                    self.log_action("resolution_documentation", "error", str(e))
                            
                            self.db.resolve_servicenow_incident(
                                incident["ticket_id"],
                                resolution_notes
                            )
                            results["incidents_resolved"] += 1
                            break
            
            self.log_action("servicenow_integration", "success",
                          f"Created {results['incidents_created']} incidents, "
                          f"resolved {results['incidents_resolved']} incidents, "
                          f"documented {results['llm_documented']} with LLM")
            
            return results
        
        except Exception as e:
            self.log_action("servicenow_integration", "error", str(e))
            return {"error": str(e)}


class AgentOrchestrator:
    """Orchestrates multi-agent system execution with LLM integration."""
    
    def __init__(self, db: Database):
        self.db = db
        self.monitoring_agent = MonitoringAgent(db)
        self.prediction_agent = PredictionAgent(db)
        self.remediation_agent = RemediationAgent(db)
        self.servicenow_agent = ServiceNowAgent(db)
    
    def execute_all_agents(self) -> Dict[str, Any]:
        """Execute all agents in sequence with LLM enhancements."""
        results = {
            "timestamp": datetime.now().isoformat(),
            "agents": {},
            "llm_integration_status": {
                "service_available": get_llm_service().is_available(),
                "model": Config.LLM_MODEL if get_llm_service().is_available() else "N/A"
            }
        }
        
        # Execute monitoring agent
        results["agents"]["monitoring"] = self.monitoring_agent.execute()
        
        # Execute prediction agent (with LLM enhancement)
        results["agents"]["prediction"] = self.prediction_agent.execute()
        
        # Execute remediation agent (with LLM planning)
        results["agents"]["remediation"] = self.remediation_agent.execute()
        
        # Execute ServiceNow agent (with LLM documentation)
        results["agents"]["servicenow"] = self.servicenow_agent.execute()
        
        return results
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get status of all agents."""
        logs = self.db.get_agent_logs(limit=50)
        
        agent_status = {}
        for log in logs:
            agent = log["agent_name"]
            if agent not in agent_status:
                agent_status[agent] = {
                    "last_action": log["action"],
                    "last_status": log["status"],
                    "last_execution": log["created_at"],
                    "total_actions": 0,
                    "successful_actions": 0
                }
            
            agent_status[agent]["total_actions"] += 1
            if log["status"] == "success":
                agent_status[agent]["successful_actions"] += 1
        
        return agent_status
