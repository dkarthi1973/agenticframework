"""
Remediation Validation Module - LLM-powered validation of remediation success
"""

from typing import Dict, Any, List
from datetime import datetime
from .llm_service import get_llm_service
from .models import Database


class RemediationValidator:
    """Validates remediation actions using LLM analysis."""
    
    def __init__(self, db: Database):
        self.db = db
        self.llm_service = get_llm_service()
    
    def validate_remediation_action(self, action_id: int, 
                                   execution_logs: str,
                                   pre_metrics: Dict[str, Any],
                                   post_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate if a remediation action was successful.
        
        Args:
            action_id: ID of remediation action
            execution_logs: Logs from playbook execution
            pre_metrics: Metrics before remediation
            post_metrics: Metrics after remediation
        
        Returns:
            Validation result with LLM assessment
        """
        # Get remediation action details
        action = self.db.get_remediation_action(action_id)
        
        if not action:
            return {"error": "Action not found"}
        
        # Prepare validation data
        remediation_data = {
            "action_type": action.get("action_type"),
            "playbook_name": action.get("playbook_name"),
            "parameters": action.get("parameters", {})
        }
        
        # Get LLM validation
        llm_validation = self.llm_service.validate_remediation(
            remediation_data,
            execution_logs,
            pre_metrics,
            post_metrics
        )
        
        # Perform rule-based validation
        rule_validation = self._perform_rule_based_validation(pre_metrics, post_metrics)
        
        # Combine validations
        result = {
            "action_id": action_id,
            "timestamp": datetime.now().isoformat(),
            "llm_validation": llm_validation,
            "rule_validation": rule_validation,
            "combined_assessment": self._combine_assessments(llm_validation, rule_validation),
            "metrics_comparison": self._compare_metrics(pre_metrics, post_metrics),
            "next_steps": self._determine_next_steps(llm_validation, rule_validation)
        }
        
        return result
    
    def _perform_rule_based_validation(self, pre_metrics: Dict[str, Any],
                                       post_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Perform rule-based validation of metrics improvement."""
        validation = {
            "improvements": [],
            "degradations": [],
            "unchanged": [],
            "overall_status": "Unknown"
        }
        
        metrics_to_check = [
            ("cpu_usage", "lower"),
            ("memory_usage", "lower"),
            ("disk_usage", "lower"),
            ("error_count", "lower"),
            ("response_time_ms", "lower"),
            ("request_count", "higher")
        ]
        
        for metric, direction in metrics_to_check:
            pre_val = pre_metrics.get(metric, 0)
            post_val = post_metrics.get(metric, 0)
            
            if direction == "lower":
                if post_val < pre_val:
                    improvement_pct = ((pre_val - post_val) / pre_val * 100) if pre_val > 0 else 0
                    validation["improvements"].append({
                        "metric": metric,
                        "improvement_percentage": round(improvement_pct, 2),
                        "before": pre_val,
                        "after": post_val
                    })
                elif post_val > pre_val:
                    degradation_pct = ((post_val - pre_val) / pre_val * 100) if pre_val > 0 else 0
                    validation["degradations"].append({
                        "metric": metric,
                        "degradation_percentage": round(degradation_pct, 2),
                        "before": pre_val,
                        "after": post_val
                    })
                else:
                    validation["unchanged"].append(metric)
            else:  # higher is better
                if post_val > pre_val:
                    improvement_pct = ((post_val - pre_val) / pre_val * 100) if pre_val > 0 else 0
                    validation["improvements"].append({
                        "metric": metric,
                        "improvement_percentage": round(improvement_pct, 2),
                        "before": pre_val,
                        "after": post_val
                    })
                elif post_val < pre_val:
                    degradation_pct = ((pre_val - post_val) / pre_val * 100) if pre_val > 0 else 0
                    validation["degradations"].append({
                        "metric": metric,
                        "degradation_percentage": round(degradation_pct, 2),
                        "before": pre_val,
                        "after": post_val
                    })
                else:
                    validation["unchanged"].append(metric)
        
        # Determine overall status
        if len(validation["improvements"]) > len(validation["degradations"]):
            validation["overall_status"] = "Success"
        elif len(validation["degradations"]) > 0:
            validation["overall_status"] = "Partial Success"
        else:
            validation["overall_status"] = "No Change"
        
        return validation
    
    def _combine_assessments(self, llm_validation: Dict[str, Any],
                            rule_validation: Dict[str, Any]) -> Dict[str, Any]:
        """Combine LLM and rule-based assessments."""
        combined = {
            "remediation_successful": False,
            "issue_resolved": False,
            "confidence": 0.0,
            "reasoning": ""
        }
        
        # Get confidence from both sources
        llm_confidence = llm_validation.get("confidence", 0.5)
        rule_success = rule_validation.get("overall_status") == "Success"
        
        # Combine confidences
        if rule_success:
            combined["confidence"] = (llm_confidence + 0.8) / 2
            combined["remediation_successful"] = True
        else:
            combined["confidence"] = (llm_confidence + 0.3) / 2
        
        # Determine if issue is resolved
        combined["issue_resolved"] = (
            llm_validation.get("issue_resolved", False) and
            rule_success
        )
        
        # Generate reasoning
        if combined["issue_resolved"]:
            combined["reasoning"] = "Issue resolved successfully based on LLM and metric analysis"
        elif combined["remediation_successful"]:
            combined["reasoning"] = "Remediation executed successfully but issue may require further action"
        else:
            combined["reasoning"] = "Remediation did not achieve desired results"
        
        return combined
    
    def _compare_metrics(self, pre_metrics: Dict[str, Any],
                        post_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Compare metrics before and after remediation."""
        comparison = {}
        
        for key in pre_metrics.keys():
            if key in post_metrics:
                pre_val = pre_metrics[key]
                post_val = post_metrics[key]
                
                if isinstance(pre_val, (int, float)) and isinstance(post_val, (int, float)):
                    if pre_val != 0:
                        change_pct = ((post_val - pre_val) / pre_val * 100)
                    else:
                        change_pct = 0
                    
                    comparison[key] = {
                        "before": pre_val,
                        "after": post_val,
                        "change_percentage": round(change_pct, 2),
                        "direction": "improved" if change_pct < 0 else "degraded" if change_pct > 0 else "unchanged"
                    }
        
        return comparison
    
    def _determine_next_steps(self, llm_validation: Dict[str, Any],
                             rule_validation: Dict[str, Any]) -> List[str]:
        """Determine next steps based on validation results."""
        next_steps = []
        
        # Check if rollback is needed
        if llm_validation.get("rollback_needed", False):
            next_steps.append("Execute rollback procedure immediately")
        
        # Check for additional actions
        if rule_validation.get("overall_status") == "Partial Success":
            next_steps.append("Monitor metrics for further degradation")
            next_steps.append("Consider additional remediation actions")
        
        # Check for follow-up actions
        if llm_validation.get("next_steps"):
            next_steps.extend(llm_validation["next_steps"])
        
        # Add monitoring recommendations
        if llm_validation.get("monitoring_metrics"):
            next_steps.append(f"Monitor: {', '.join(llm_validation['monitoring_metrics'])}")
        
        # If successful, add documentation step
        if llm_validation.get("issue_resolved", False):
            next_steps.append("Generate resolution documentation")
            next_steps.append("Update knowledge base")
        
        return next_steps if next_steps else ["Continue monitoring"]
    
    def validate_all_pending_actions(self) -> Dict[str, Any]:
        """Validate all pending remediation actions."""
        pending_actions = self.db.get_pending_remediation_actions()
        
        results = {
            "total_actions": len(pending_actions),
            "validated": 0,
            "successful": 0,
            "failed": 0,
            "validations": []
        }
        
        for action in pending_actions:
            # Get metrics before and after
            # (In real scenario, these would be captured during execution)
            pre_metrics = self.db.get_latest_health_metrics(
                action.get("middleware_id"), limit=1
            )
            post_metrics = self.db.get_latest_health_metrics(
                action.get("middleware_id"), limit=1
            )
            
            if pre_metrics and post_metrics:
                validation = self.validate_remediation_action(
                    action["id"],
                    "Mock execution logs",
                    pre_metrics[0] if pre_metrics else {},
                    post_metrics[0] if post_metrics else {}
                )
                
                results["validations"].append(validation)
                results["validated"] += 1
                
                if validation.get("combined_assessment", {}).get("issue_resolved"):
                    results["successful"] += 1
                else:
                    results["failed"] += 1
        
        return results
