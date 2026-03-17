"""
Ansible integration module for executing remediation playbooks.
Supports both real Ansible execution and mock execution for testing.
"""

import subprocess
import json
import os
from typing import Dict, Any, List, Optional
from datetime import datetime
from .models import Database
from .config import Config

class AnsibleExecutor:
    """Executes Ansible playbooks for remediation."""
    
    def __init__(self, db: Database):
        self.db = db
        self.config = Config
        self.playbooks_path = Config.ANSIBLE_PLAYBOOKS_PATH
        self.inventory_path = Config.ANSIBLE_INVENTORY_PATH
    
    def execute_playbook(self, playbook_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute an Ansible playbook.
        If ANSIBLE_MOCK_EXECUTION is true, simulates execution.
        """
        
        if self.config.ANSIBLE_MOCK_EXECUTION:
            return self._mock_execute_playbook(playbook_name, parameters)
        else:
            return self._real_execute_playbook(playbook_name, parameters)
    
    def _real_execute_playbook(self, playbook_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute real Ansible playbook."""
        
        try:
            playbook_path = os.path.join(self.playbooks_path, playbook_name)
            
            if not os.path.exists(playbook_path):
                return {
                    "status": "error",
                    "message": f"Playbook not found: {playbook_path}",
                    "playbook": playbook_name
                }
            
            # Build ansible-playbook command
            cmd = [
                "ansible-playbook",
                playbook_path,
                "-i", self.inventory_path,
                "-e", json.dumps(parameters)
            ]
            
            # Execute playbook
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            return {
                "status": "success" if result.returncode == 0 else "error",
                "playbook": playbook_name,
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "executed_at": datetime.now().isoformat()
            }
        
        except subprocess.TimeoutExpired:
            return {
                "status": "timeout",
                "playbook": playbook_name,
                "message": "Playbook execution timed out after 300 seconds"
            }
        
        except Exception as e:
            return {
                "status": "error",
                "playbook": playbook_name,
                "message": str(e)
            }
    
    def _mock_execute_playbook(self, playbook_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock Ansible playbook execution for testing."""
        
        # Simulate different playbook types
        playbook_handlers = {
            "renew_ssl_certificate.yml": self._mock_renew_ssl,
            "optimize_performance.yml": self._mock_optimize_performance,
            "restart_service.yml": self._mock_restart_service,
            "cleanup_logs.yml": self._mock_cleanup_logs,
            "analyze_logs.yml": self._mock_analyze_logs,
            "apply_security_patch.yml": self._mock_apply_patch,
            "restore_configuration.yml": self._mock_restore_config
        }
        
        handler = playbook_handlers.get(playbook_name)
        
        if handler:
            return handler(parameters)
        else:
            return {
                "status": "error",
                "playbook": playbook_name,
                "message": f"Unknown playbook: {playbook_name}"
            }
    
    def _mock_renew_ssl(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock SSL certificate renewal."""
        return {
            "status": "success",
            "playbook": "renew_ssl_certificate.yml",
            "action": "ssl_renewal",
            "middleware": parameters.get("middleware_name"),
            "result": {
                "old_cert_expiry": "2024-03-20",
                "new_cert_expiry": "2025-03-20",
                "renewal_date": datetime.now().isoformat(),
                "certificate_path": "/etc/ssl/certs/middleware.crt"
            },
            "stdout": "SSL certificate renewed successfully",
            "executed_at": datetime.now().isoformat()
        }
    
    def _mock_optimize_performance(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock performance optimization."""
        optimization_type = parameters.get("optimization_type", "general")
        
        return {
            "status": "success",
            "playbook": "optimize_performance.yml",
            "action": "performance_optimization",
            "middleware": parameters.get("middleware_name"),
            "optimization_type": optimization_type,
            "result": {
                "thread_pool_optimized": True,
                "cache_settings_updated": True,
                "connection_timeout_adjusted": True,
                "previous_response_time_ms": 850,
                "new_response_time_ms": 450,
                "improvement_percentage": 47.1
            },
            "stdout": f"Performance optimization ({optimization_type}) completed successfully",
            "executed_at": datetime.now().isoformat()
        }
    
    def _mock_restart_service(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock service restart."""
        return {
            "status": "success",
            "playbook": "restart_service.yml",
            "action": "service_restart",
            "middleware": parameters.get("middleware_name"),
            "service_type": parameters.get("service_type"),
            "result": {
                "service_stopped": True,
                "service_started": True,
                "downtime_seconds": 12,
                "health_check_passed": True,
                "memory_freed_mb": 2048
            },
            "stdout": "Service restarted successfully with health check passed",
            "executed_at": datetime.now().isoformat()
        }
    
    def _mock_cleanup_logs(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock log cleanup."""
        return {
            "status": "success",
            "playbook": "cleanup_logs.yml",
            "action": "disk_cleanup",
            "middleware": parameters.get("middleware_name"),
            "cleanup_target": parameters.get("cleanup_target"),
            "result": {
                "logs_archived": 150,
                "logs_deleted": 45,
                "space_freed_gb": 12.5,
                "disk_usage_before": 92,
                "disk_usage_after": 78
            },
            "stdout": "Log cleanup completed. Freed 12.5 GB of disk space",
            "executed_at": datetime.now().isoformat()
        }
    
    def _mock_analyze_logs(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock log analysis."""
        return {
            "status": "success",
            "playbook": "analyze_logs.yml",
            "action": "log_analysis",
            "middleware": parameters.get("middleware_name"),
            "log_type": parameters.get("log_type"),
            "result": {
                "total_errors": 2847,
                "critical_errors": 12,
                "top_error_type": "Connection timeout",
                "error_frequency": "Every 5 minutes",
                "root_cause": "Database connection pool exhaustion",
                "recommendation": "Increase connection pool size"
            },
            "stdout": "Log analysis completed. Found 12 critical errors",
            "executed_at": datetime.now().isoformat()
        }
    
    def _mock_apply_patch(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock security patch application."""
        return {
            "status": "success",
            "playbook": "apply_security_patch.yml",
            "action": "security_patch",
            "middleware": parameters.get("middleware_name"),
            "result": {
                "patch_version": "2024.03.001",
                "vulnerabilities_fixed": 5,
                "cves_addressed": ["CVE-2024-1234", "CVE-2024-1235"],
                "downtime_required": False,
                "rollback_available": True
            },
            "stdout": "Security patch applied successfully. 5 vulnerabilities fixed",
            "executed_at": datetime.now().isoformat()
        }
    
    def _mock_restore_config(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock configuration restoration."""
        return {
            "status": "success",
            "playbook": "restore_configuration.yml",
            "action": "config_restore",
            "middleware": parameters.get("middleware_name"),
            "result": {
                "config_files_restored": 8,
                "backup_timestamp": "2024-03-15T10:30:00Z",
                "drift_detected": 3,
                "drift_corrected": 3,
                "service_restarted": True
            },
            "stdout": "Configuration restored from backup. 3 drift issues corrected",
            "executed_at": datetime.now().isoformat()
        }

class AnsiblePlaybookManager:
    """Manages Ansible playbook execution and tracking."""
    
    def __init__(self, db: Database):
        self.db = db
        self.executor = AnsibleExecutor(db)
    
    def execute_remediation_action(self, action_id: int) -> Dict[str, Any]:
        """Execute a remediation action using Ansible."""
        
        try:
            # Get pending remediation actions
            actions = self.db.get_pending_remediation_actions()
            
            # Find the specific action
            action = None
            for a in actions:
                if a["id"] == action_id:
                    action = a
                    break
            
            if not action:
                return {"error": f"Action {action_id} not found"}
            
            # Parse parameters
            parameters = json.loads(action.get("parameters", "{}"))
            
            # Execute playbook
            result = self.executor.execute_playbook(
                action["playbook_name"],
                parameters
            )
            
            # Update action status
            status = "success" if result.get("status") == "success" else "failed"
            result_str = json.dumps(result)
            
            self.db.update_remediation_action(action_id, status, result_str)
            
            return {
                "action_id": action_id,
                "status": status,
                "execution_result": result
            }
        
        except Exception as e:
            return {"error": str(e)}
    
    def execute_all_pending_actions(self) -> Dict[str, Any]:
        """Execute all pending remediation actions."""
        
        actions = self.db.get_pending_remediation_actions()
        
        results = {
            "total_actions": len(actions),
            "executed": 0,
            "succeeded": 0,
            "failed": 0,
            "actions": []
        }
        
        for action in actions:
            result = self.execute_remediation_action(action["id"])
            results["executed"] += 1
            
            if "error" not in result:
                if result.get("status") == "success":
                    results["succeeded"] += 1
                else:
                    results["failed"] += 1
                
                results["actions"].append(result)
        
        return results
    
    def get_playbook_list(self) -> List[Dict[str, Any]]:
        """Get list of available playbooks."""
        
        playbooks = []
        
        for playbook_name, details in Config.REMEDIATION_PLAYBOOKS.items():
            playbooks.append({
                "name": playbook_name,
                "file": details,
                "description": Config.ISSUE_TYPES.get(
                    playbook_name.replace(".yml", ""),
                    {}
                ).get("description", "")
            })
        
        return playbooks
