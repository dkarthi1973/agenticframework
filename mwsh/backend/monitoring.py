"""
Middleware monitoring engine for health checks and metric collection.
"""

import random
import math
from datetime import datetime, timedelta
from typing import Dict, Any, List
from .models import Database
from .config import Config

class MiddlewareMonitor:
    """Monitors middleware health and collects metrics."""
    
    def __init__(self, db: Database):
        self.db = db
        self.config = Config
    
    def perform_health_check(self, middleware_id: int) -> Dict[str, Any]:
        """
        Perform a health check on a middleware instance.
        Simulates real health check by generating realistic metrics.
        """
        middleware = self.db.get_middleware_instance(middleware_id)
        if not middleware:
            return {"error": "Middleware instance not found"}
        
        # Generate realistic metrics
        metrics = self._generate_metrics(middleware)
        
        # Determine overall health status
        status = self._determine_health_status(metrics)
        
        # Update middleware status
        self.db.update_middleware_status(middleware_id, status)
        
        # Record metrics
        self.db.add_health_metric(middleware_id, **metrics)
        
        return {
            "middleware_id": middleware_id,
            "middleware_name": middleware["name"],
            "status": status,
            "metrics": metrics,
            "timestamp": datetime.now().isoformat()
        }
    
    def _generate_metrics(self, middleware: Dict[str, Any]) -> Dict[str, Any]:
        """Generate realistic health metrics for a middleware instance."""
        
        # Base metrics with some randomness
        cpu_usage = self._generate_cpu_usage(middleware["type"])
        memory_usage = self._generate_memory_usage(middleware["type"])
        disk_usage = self._generate_disk_usage()
        request_count = random.randint(100, 10000)
        error_count = random.randint(0, int(request_count * 0.1))
        response_time_ms = self._generate_response_time(middleware["type"])
        ssl_cert_expiry_days = self._generate_ssl_cert_expiry()
        
        return {
            "cpu_usage": round(cpu_usage, 2),
            "memory_usage": round(memory_usage, 2),
            "disk_usage": round(disk_usage, 2),
            "request_count": request_count,
            "error_count": error_count,
            "response_time_ms": round(response_time_ms, 2),
            "ssl_cert_expiry_days": ssl_cert_expiry_days
        }
    
    def _generate_cpu_usage(self, middleware_type: str) -> float:
        """Generate CPU usage based on middleware type."""
        base_usage = {
            "Apache": 25,
            "Tomcat": 35,
            "WebLogic": 45,
            "WebSphere": 50
        }.get(middleware_type, 30)
        
        # Add some variance
        variance = random.gauss(0, 15)
        usage = base_usage + variance
        return max(0, min(100, usage))
    
    def _generate_memory_usage(self, middleware_type: str) -> float:
        """Generate memory usage based on middleware type."""
        base_usage = {
            "Apache": 20,
            "Tomcat": 40,
            "WebLogic": 60,
            "WebSphere": 65
        }.get(middleware_type, 30)
        
        # Add some variance
        variance = random.gauss(0, 12)
        usage = base_usage + variance
        return max(0, min(100, usage))
    
    def _generate_disk_usage(self) -> float:
        """Generate disk usage."""
        base_usage = 65
        variance = random.gauss(0, 8)
        usage = base_usage + variance
        return max(0, min(100, usage))
    
    def _generate_response_time(self, middleware_type: str) -> float:
        """Generate response time based on middleware type."""
        base_time = {
            "Apache": 50,
            "Tomcat": 100,
            "WebLogic": 150,
            "WebSphere": 200
        }.get(middleware_type, 100)
        
        # Add some variance
        variance = random.gauss(0, 50)
        time = base_time + variance
        return max(10, time)
    
    def _generate_ssl_cert_expiry(self) -> int:
        """Generate SSL certificate expiry days."""
        # Most certs are valid, some are expiring soon
        if random.random() < 0.1:  # 10% chance of expiring soon
            return random.randint(1, 30)
        else:
            return random.randint(100, 365)
    
    def _determine_health_status(self, metrics: Dict[str, Any]) -> str:
        """Determine overall health status based on metrics."""
        
        critical_issues = 0
        warning_issues = 0
        
        # Check CPU
        if metrics["cpu_usage"] > self.config.CPU_THRESHOLD:
            critical_issues += 1
        elif metrics["cpu_usage"] > self.config.CPU_THRESHOLD * 0.8:
            warning_issues += 1
        
        # Check Memory
        if metrics["memory_usage"] > self.config.MEMORY_THRESHOLD:
            critical_issues += 1
        elif metrics["memory_usage"] > self.config.MEMORY_THRESHOLD * 0.8:
            warning_issues += 1
        
        # Check Disk
        if metrics["disk_usage"] > self.config.DISK_THRESHOLD:
            critical_issues += 1
        elif metrics["disk_usage"] > self.config.DISK_THRESHOLD * 0.8:
            warning_issues += 1
        
        # Check Error Rate
        if metrics["request_count"] > 0:
            error_rate = (metrics["error_count"] / metrics["request_count"]) * 100
            if error_rate > self.config.ERROR_RATE_THRESHOLD:
                critical_issues += 1
            elif error_rate > self.config.ERROR_RATE_THRESHOLD * 0.5:
                warning_issues += 1
        
        # Check Response Time
        if metrics["response_time_ms"] > self.config.RESPONSE_TIME_THRESHOLD_MS:
            critical_issues += 1
        elif metrics["response_time_ms"] > self.config.RESPONSE_TIME_THRESHOLD_MS * 0.8:
            warning_issues += 1
        
        # Check SSL Certificate
        if metrics["ssl_cert_expiry_days"] < self.config.SSL_CERT_EXPIRY_THRESHOLD_DAYS:
            critical_issues += 1
        
        # Determine status
        if critical_issues >= 2:
            return "critical"
        elif critical_issues >= 1 or warning_issues >= 2:
            return "warning"
        elif warning_issues >= 1:
            return "degraded"
        else:
            return "healthy"
    
    def check_all_middleware(self) -> List[Dict[str, Any]]:
        """Perform health checks on all middleware instances."""
        instances = self.db.get_all_middleware_instances()
        results = []
        
        for instance in instances:
            result = self.perform_health_check(instance["id"])
            results.append(result)
        
        return results
    
    def get_health_summary(self) -> Dict[str, Any]:
        """Get a summary of all middleware health."""
        instances = self.db.get_all_middleware_instances()
        
        summary = {
            "total_instances": len(instances),
            "healthy": 0,
            "degraded": 0,
            "warning": 0,
            "critical": 0,
            "instances": []
        }
        
        for instance in instances:
            status = instance["status"]
            summary[status] = summary.get(status, 0) + 1
            
            # Get latest metrics
            metrics = self.db.get_latest_health_metrics(instance["id"], limit=1)
            latest_metric = metrics[0] if metrics else None
            
            summary["instances"].append({
                "id": instance["id"],
                "name": instance["name"],
                "type": instance["type"],
                "status": status,
                "latest_metric": latest_metric
            })
        
        return summary
    
    def analyze_trends(self, middleware_id: int, metric_name: str, hours: int = 24) -> Dict[str, Any]:
        """Analyze trends for a specific metric over time."""
        
        metrics = self.db.get_latest_health_metrics(middleware_id, limit=100)
        
        # Filter metrics from the last N hours
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_metrics = [
            m for m in metrics 
            if datetime.fromisoformat(m["recorded_at"]) > cutoff_time
        ]
        
        if not recent_metrics or metric_name not in recent_metrics[0]:
            return {"error": f"No data available for metric: {metric_name}"}
        
        values = [m[metric_name] for m in recent_metrics if m[metric_name] is not None]
        
        if not values:
            return {"error": f"No values found for metric: {metric_name}"}
        
        return {
            "metric": metric_name,
            "hours": hours,
            "count": len(values),
            "current": values[0],
            "average": round(sum(values) / len(values), 2),
            "min": round(min(values), 2),
            "max": round(max(values), 2),
            "trend": "increasing" if values[0] > values[-1] else "decreasing",
            "values": values
        }
