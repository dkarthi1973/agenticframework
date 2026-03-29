"""
Configuration module for the Proactive Middleware Self-Healing Platform.
"""

import os
from typing import Dict, Any

class Config:
    """Platform configuration."""
    
    # Database
    DATABASE_PATH = os.getenv("DATABASE_PATH", "data/middleware_platform.db")
    
    # FastAPI
    API_HOST = os.getenv("API_HOST", "127.0.0.1")
    API_PORT = int(os.getenv("API_PORT", 8000))
    API_TITLE = "Proactive Middleware Self-Healing Platform"
    API_VERSION = "1.0.0"
    
    # Monitoring
    HEALTH_CHECK_INTERVAL_SECONDS = int(os.getenv("HEALTH_CHECK_INTERVAL", 60))
    PREDICTION_CHECK_INTERVAL_SECONDS = int(os.getenv("PREDICTION_CHECK_INTERVAL", 300))
    REMEDIATION_CHECK_INTERVAL_SECONDS = int(os.getenv("REMEDIATION_CHECK_INTERVAL", 120))
    
    # Prediction thresholds
    CPU_THRESHOLD = float(os.getenv("CPU_THRESHOLD", 80.0))
    MEMORY_THRESHOLD = float(os.getenv("MEMORY_THRESHOLD", 85.0))
    DISK_THRESHOLD = float(os.getenv("DISK_THRESHOLD", 90.0))
    ERROR_RATE_THRESHOLD = float(os.getenv("ERROR_RATE_THRESHOLD", 5.0))
    RESPONSE_TIME_THRESHOLD_MS = float(os.getenv("RESPONSE_TIME_THRESHOLD_MS", 1000.0))
    SSL_CERT_EXPIRY_THRESHOLD_DAYS = int(os.getenv("SSL_CERT_EXPIRY_THRESHOLD_DAYS", 30))
    
    # LLM/AI Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4.1-mini")
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", 0.7))
    
    # Ansible Configuration
    ANSIBLE_PLAYBOOKS_PATH = os.getenv("ANSIBLE_PLAYBOOKS_PATH", "ansible/playbooks")
    ANSIBLE_INVENTORY_PATH = os.getenv("ANSIBLE_INVENTORY_PATH", "ansible/inventory.ini")
    ANSIBLE_MOCK_EXECUTION = os.getenv("ANSIBLE_MOCK_EXECUTION", "true").lower() == "true"
    
    # ServiceNow Configuration
    SERVICENOW_MOCK_MODE = os.getenv("SERVICENOW_MOCK_MODE", "true").lower() == "true"
    SERVICENOW_INSTANCE = os.getenv("SERVICENOW_INSTANCE", "dev12345")
    SERVICENOW_API_USER = os.getenv("SERVICENOW_API_USER", "admin")
    SERVICENOW_API_PASSWORD = os.getenv("SERVICENOW_API_PASSWORD", "password")
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", "logs/platform.log")
    
    # Middleware Defaults
    DEFAULT_MIDDLEWARE_INSTANCES = [
        {
            "name": "apache-prod-01",
            "type": "Apache",
            "host": "192.168.1.10",
            "port": 80
        },
        {
            "name": "tomcat-prod-01",
            "type": "Tomcat",
            "host": "192.168.1.20",
            "port": 8080
        },
        {
            "name": "weblogic-prod-01",
            "type": "WebLogic",
            "host": "192.168.1.30",
            "port": 7001
        },
        {
            "name": "websphere-prod-01",
            "type": "WebSphere",
            "host": "192.168.1.40",
            "port": 9080
        }
    ]
    
    # Prediction Issue Types
    ISSUE_TYPES = {
        "ssl_certificate_expiry": {
            "description": "SSL certificate is expiring soon",
            "remediation": "renew_ssl_certificate"
        },
        "high_cpu_usage": {
            "description": "CPU usage is critically high",
            "remediation": "optimize_performance"
        },
        "high_memory_usage": {
            "description": "Memory usage is critically high",
            "remediation": "restart_service"
        },
        "disk_space_critical": {
            "description": "Disk space is running out",
            "remediation": "cleanup_logs"
        },
        "high_error_rate": {
            "description": "Error rate is abnormally high",
            "remediation": "analyze_logs"
        },
        "slow_response_time": {
            "description": "Response time is degraded",
            "remediation": "optimize_performance"
        },
        "security_patch_available": {
            "description": "Security patch is available",
            "remediation": "apply_security_patch"
        },
        "configuration_drift": {
            "description": "Configuration has drifted from baseline",
            "remediation": "restore_configuration"
        }
    }
    
    # Remediation Playbooks
    REMEDIATION_PLAYBOOKS = {
        "renew_ssl_certificate": "renew_ssl_certificate.yml",
        "optimize_performance": "optimize_performance.yml",
        "restart_service": "restart_service.yml",
        "cleanup_logs": "cleanup_logs.yml",
        "analyze_logs": "analyze_logs.yml",
        "apply_security_patch": "apply_security_patch.yml",
        "restore_configuration": "restore_configuration.yml"
    }
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            key: getattr(cls, key)
            for key in dir(cls)
            if not key.startswith('_') and key.isupper()
        }
