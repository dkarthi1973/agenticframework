"""
Ticket Analysis Module - LLM-powered ticket classification and analysis
"""

from typing import Dict, Any
from .llm_service import get_llm_service
from .models import Database


class TicketAnalyzer:
    """Analyzes tickets using LLM for intelligent classification."""
    
    def __init__(self, db: Database):
        self.db = db
        self.llm_service = get_llm_service()
    
    def analyze_ticket_for_creation(self, ticket_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze a ticket before creation to extract insights and recommendations.
        
        Args:
            ticket_data: Ticket information
                - title: Ticket title
                - description: Ticket description
                - middleware_id: ID of affected middleware
                - severity: Severity level
        
        Returns:
            Analysis with recommendations
        """
        # Get middleware details
        middleware = self.db.get_middleware_instance(ticket_data.get("middleware_id"))
        
        analysis_input = {
            "title": ticket_data.get("title", ""),
            "description": ticket_data.get("description", ""),
            "middleware_type": middleware.get("type", "Unknown") if middleware else "Unknown",
            "severity": ticket_data.get("severity", "medium")
        }
        
        # Get LLM analysis
        llm_analysis = self.llm_service.analyze_ticket(analysis_input)
        
        # Combine with ticket data
        result = {
            "ticket_data": ticket_data,
            "llm_analysis": llm_analysis,
            "recommendations": self._generate_recommendations(llm_analysis),
            "estimated_resolution_time_minutes": self._estimate_resolution_time(llm_analysis),
            "similar_past_tickets": self._find_similar_tickets(analysis_input),
            "preventive_measures": self._suggest_preventive_measures(llm_analysis)
        }
        
        return result
    
    def _generate_recommendations(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate actionable recommendations from analysis."""
        recommendations = {
            "immediate_actions": [],
            "short_term_actions": [],
            "long_term_actions": []
        }
        
        # Based on risk level
        risk_level = analysis.get("risk_level", "Medium")
        if risk_level == "Critical":
            recommendations["immediate_actions"].append("Escalate to senior engineer")
            recommendations["immediate_actions"].append("Begin remediation immediately")
        elif risk_level == "High":
            recommendations["immediate_actions"].append("Assign to engineer")
            recommendations["short_term_actions"].append("Schedule remediation in next 2 hours")
        
        # Based on issue category
        issue_category = analysis.get("issue_category", "Other")
        if issue_category == "SSL":
            recommendations["short_term_actions"].append("Verify certificate validity")
            recommendations["long_term_actions"].append("Implement certificate auto-renewal")
        elif issue_category == "CPU":
            recommendations["short_term_actions"].append("Monitor CPU trends")
            recommendations["long_term_actions"].append("Optimize application performance")
        elif issue_category == "Memory":
            recommendations["short_term_actions"].append("Check for memory leaks")
            recommendations["long_term_actions"].append("Increase memory allocation")
        elif issue_category == "Disk":
            recommendations["short_term_actions"].append("Clean up old logs")
            recommendations["long_term_actions"].append("Implement log rotation")
        
        return recommendations
    
    def _estimate_resolution_time(self, analysis: Dict[str, Any]) -> int:
        """Estimate resolution time in minutes."""
        issue_category = analysis.get("issue_category", "Other")
        urgency = analysis.get("urgency", "Medium")
        
        base_times = {
            "SSL": 20,
            "CPU": 30,
            "Memory": 25,
            "Disk": 15,
            "Config": 40,
            "Security": 60,
            "Other": 45
        }
        
        base_time = base_times.get(issue_category, 45)
        
        # Adjust based on urgency
        if urgency == "Critical":
            return int(base_time * 0.5)
        elif urgency == "High":
            return int(base_time * 0.75)
        else:
            return base_time
    
    def _find_similar_tickets(self, ticket_data: Dict[str, Any]) -> list:
        """Find similar past tickets."""
        # Get recent incidents
        incidents = self.db.get_all_servicenow_incidents()
        
        similar = []
        issue_type = ticket_data.get("title", "").lower()
        
        for incident in incidents[-20:]:  # Check last 20
            incident_title = incident.get("title", "").lower()
            if any(word in incident_title for word in issue_type.split()):
                similar.append({
                    "ticket_id": incident.get("ticket_id"),
                    "title": incident.get("title"),
                    "status": incident.get("status"),
                    "resolution_time_minutes": incident.get("resolution_time_minutes")
                })
        
        return similar[:3]  # Return top 3
    
    def _suggest_preventive_measures(self, analysis: Dict[str, Any]) -> list:
        """Suggest preventive measures."""
        measures = []
        issue_category = analysis.get("issue_category", "Other")
        
        preventive_map = {
            "SSL": [
                "Implement certificate expiry monitoring",
                "Set up automated certificate renewal",
                "Create calendar reminders for certificate checks"
            ],
            "CPU": [
                "Implement CPU usage monitoring and alerting",
                "Optimize application code for performance",
                "Set up auto-scaling based on CPU usage"
            ],
            "Memory": [
                "Implement memory leak detection",
                "Set up memory usage monitoring",
                "Configure memory limits and alerts"
            ],
            "Disk": [
                "Implement log rotation policies",
                "Set up disk usage monitoring",
                "Configure automatic cleanup of old files"
            ],
            "Config": [
                "Implement configuration backup system",
                "Use version control for configurations",
                "Set up configuration change notifications"
            ],
            "Security": [
                "Implement automated security scanning",
                "Set up patch management system",
                "Enable security event logging"
            ]
        }
        
        return preventive_map.get(issue_category, [
            "Implement comprehensive monitoring",
            "Set up alerting system",
            "Create runbooks for common issues"
        ])
