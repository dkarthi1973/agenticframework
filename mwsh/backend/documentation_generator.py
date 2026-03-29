"""
Documentation Generator Module - LLM-powered generation of resolution documentation
and knowledge base articles
"""

from typing import Dict, Any, List
from datetime import datetime
from .llm_service import get_llm_service
from .models import Database


class DocumentationGenerator:
    """Generates comprehensive documentation using LLM."""
    
    def __init__(self, db: Database):
        self.db = db
        self.llm_service = get_llm_service()
    
    def generate_resolution_document(self, ticket_id: str,
                                    ticket_data: Dict[str, Any],
                                    remediation_history: List[Dict[str, Any]],
                                    validation_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate comprehensive resolution documentation.
        
        Args:
            ticket_id: ServiceNow ticket ID
            ticket_data: Original ticket information
            remediation_history: List of remediation actions taken
            validation_result: Validation results
        
        Returns:
            Generated documentation
        """
        # Get LLM-generated documentation
        llm_doc = self.llm_service.generate_resolution_documentation(
            ticket_data,
            remediation_history,
            validation_result
        )
        
        # Create comprehensive document
        document = {
            "ticket_id": ticket_id,
            "generated_at": datetime.now().isoformat(),
            "resolution_summary": llm_doc.get("resolution_summary", ""),
            "root_cause_analysis": llm_doc.get("root_cause_analysis", ""),
            "remediation_steps": llm_doc.get("remediation_steps", []),
            "resolution_time_minutes": llm_doc.get("resolution_time_minutes", 0),
            "time_saved_vs_manual": llm_doc.get("time_saved_vs_manual", ""),
            "knowledge_base_entry": self._create_kb_entry(llm_doc, ticket_data),
            "patterns_identified": llm_doc.get("patterns_identified", []),
            "prevention_recommendations": llm_doc.get("prevention_recommendations", []),
            "lessons_learned": llm_doc.get("lessons_learned", []),
            "related_documentation": self._find_related_docs(ticket_data),
            "metrics_before_after": self._extract_metrics_comparison(remediation_history),
            "team_notifications": self._generate_team_notifications(llm_doc, ticket_data),
            "llm_generated": llm_doc.get("llm_generated", False)
        }
        
        # Store in database
        self._store_documentation(ticket_id, document)
        
        return document
    
    def _create_kb_entry(self, llm_doc: Dict[str, Any],
                        ticket_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create knowledge base entry from documentation."""
        kb_entry = {
            "title": llm_doc.get("knowledge_base_entry", "Incident Resolution"),
            "category": self._determine_kb_category(ticket_data),
            "middleware_type": ticket_data.get("middleware_type", "Unknown"),
            "issue_type": ticket_data.get("title", ""),
            "severity": ticket_data.get("severity", "medium"),
            "content": {
                "problem_statement": ticket_data.get("description", ""),
                "root_cause": llm_doc.get("root_cause_analysis", ""),
                "solution": "\n".join(llm_doc.get("remediation_steps", [])),
                "prevention": "\n".join(llm_doc.get("prevention_recommendations", []))
            },
            "tags": self._generate_tags(ticket_data, llm_doc),
            "searchable": True,
            "created_at": datetime.now().isoformat(),
            "views": 0,
            "helpful_count": 0
        }
        
        return kb_entry
    
    def _determine_kb_category(self, ticket_data: Dict[str, Any]) -> str:
        """Determine KB category from ticket."""
        title = ticket_data.get("title", "").lower()
        
        if "ssl" in title or "certificate" in title:
            return "SSL/Certificates"
        elif "cpu" in title or "processor" in title:
            return "Performance/CPU"
        elif "memory" in title or "ram" in title:
            return "Performance/Memory"
        elif "disk" in title or "space" in title:
            return "Storage/Disk"
        elif "config" in title:
            return "Configuration"
        elif "security" in title or "patch" in title:
            return "Security"
        elif "error" in title or "failure" in title:
            return "Troubleshooting"
        else:
            return "General"
    
    def _generate_tags(self, ticket_data: Dict[str, Any],
                      llm_doc: Dict[str, Any]) -> List[str]:
        """Generate tags for KB entry."""
        tags = []
        
        # Add middleware type
        middleware_type = ticket_data.get("middleware_type", "").lower()
        if middleware_type:
            tags.append(middleware_type)
        
        # Add severity
        severity = ticket_data.get("severity", "").lower()
        if severity:
            tags.append(f"severity-{severity}")
        
        # Add patterns
        patterns = llm_doc.get("patterns_identified", [])
        for pattern in patterns[:3]:
            tags.append(pattern.lower().replace(" ", "-"))
        
        # Add issue type from title
        title = ticket_data.get("title", "").lower()
        if "ssl" in title:
            tags.append("ssl")
        if "cpu" in title:
            tags.append("cpu")
        if "memory" in title:
            tags.append("memory")
        if "disk" in title:
            tags.append("disk")
        
        return list(set(tags))  # Remove duplicates
    
    def _find_related_docs(self, ticket_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find related documentation."""
        related = []
        
        # In a real system, this would search a knowledge base
        # For now, return empty list
        
        return related
    
    def _extract_metrics_comparison(self, remediation_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract metrics comparison from remediation history."""
        comparison = {
            "actions_taken": len(remediation_history),
            "action_types": [],
            "total_duration_minutes": 0
        }
        
        for action in remediation_history:
            action_type = action.get("action_type", "unknown")
            if action_type not in comparison["action_types"]:
                comparison["action_types"].append(action_type)
        
        return comparison
    
    def _generate_team_notifications(self, llm_doc: Dict[str, Any],
                                    ticket_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate notifications for team."""
        notifications = {
            "email_summary": self._create_email_summary(llm_doc, ticket_data),
            "slack_message": self._create_slack_message(llm_doc, ticket_data),
            "teams_message": self._create_teams_message(llm_doc, ticket_data),
            "kb_update_notification": self._create_kb_notification(llm_doc)
        }
        
        return notifications
    
    def _create_email_summary(self, llm_doc: Dict[str, Any],
                             ticket_data: Dict[str, Any]) -> str:
        """Create email summary."""
        return f"""
Subject: Incident Resolved - {ticket_data.get('title', 'Unknown Issue')}

Dear Team,

An incident has been automatically resolved by our AI-powered middleware self-healing platform.

Incident: {ticket_data.get('title', 'Unknown')}
Severity: {ticket_data.get('severity', 'Medium')}
Resolution Time: {llm_doc.get('resolution_time_minutes', 0)} minutes
Time Saved: {llm_doc.get('time_saved_vs_manual', 'N/A')}

Summary: {llm_doc.get('resolution_summary', 'Issue resolved')}

Key Learnings:
{chr(10).join('- ' + lesson for lesson in llm_doc.get('lessons_learned', []))}

Prevention Recommendations:
{chr(10).join('- ' + rec for rec in llm_doc.get('prevention_recommendations', []))}

Best Regards,
Proactive Middleware Self-Healing Platform
"""
    
    def _create_slack_message(self, llm_doc: Dict[str, Any],
                             ticket_data: Dict[str, Any]) -> str:
        """Create Slack message."""
        return f"""
:white_check_mark: Incident Resolved!

*{ticket_data.get('title', 'Unknown Issue')}*
Severity: {ticket_data.get('severity', 'Medium')}
Resolution Time: {llm_doc.get('resolution_time_minutes', 0)} minutes
Time Saved: {llm_doc.get('time_saved_vs_manual', 'N/A')}

Summary: {llm_doc.get('resolution_summary', 'Issue resolved')}
"""
    
    def _create_teams_message(self, llm_doc: Dict[str, Any],
                             ticket_data: Dict[str, Any]) -> str:
        """Create Teams message."""
        return f"""
Incident Resolved - {ticket_data.get('title', 'Unknown Issue')}

Resolution Summary: {llm_doc.get('resolution_summary', 'Issue resolved')}
Time Saved: {llm_doc.get('time_saved_vs_manual', 'N/A')}
"""
    
    def _create_kb_notification(self, llm_doc: Dict[str, Any]) -> str:
        """Create KB update notification."""
        return f"""
New Knowledge Base Article Created:
Title: {llm_doc.get('knowledge_base_entry', 'New Article')}
Category: Incident Resolution
Status: Published
"""
    
    def _store_documentation(self, ticket_id: str, document: Dict[str, Any]):
        """Store documentation in database."""
        try:
            # In a real system, this would store in a documentation database
            # For now, we just log it
            import json
            self.db.add_agent_log(
                "documentation_generator",
                "document_created",
                "success",
                json.dumps({
                    "ticket_id": ticket_id,
                    "kb_title": document.get("knowledge_base_entry", {}).get("title")
                })
            )
        except Exception as e:
            self.db.add_agent_log(
                "documentation_generator",
                "document_storage",
                "error",
                str(e)
            )
    
    def generate_learning_report(self, days: int = 30) -> Dict[str, Any]:
        """Generate learning report from historical incidents."""
        # Get historical incidents
        incidents = self.db.get_all_servicenow_incidents()
        
        # Get LLM analysis for patterns
        llm_analysis = self.llm_service.analyze_patterns_for_learning(incidents)
        
        report = {
            "period_days": days,
            "generated_at": datetime.now().isoformat(),
            "total_incidents": len(incidents),
            "common_issues": llm_analysis.get("common_issues", []),
            "issue_frequency": llm_analysis.get("issue_frequency", {}),
            "seasonal_patterns": llm_analysis.get("seasonal_patterns", ""),
            "root_cause_patterns": llm_analysis.get("root_cause_patterns", []),
            "effective_remediations": llm_analysis.get("effective_remediations", []),
            "prevention_strategies": llm_analysis.get("prevention_strategies", []),
            "prediction_improvements": llm_analysis.get("prediction_improvements", ""),
            "model_updates": llm_analysis.get("model_updates", []),
            "recommendations": self._generate_recommendations(llm_analysis)
        }
        
        return report
    
    def _generate_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations from analysis."""
        recommendations = []
        
        # Add prevention strategies
        for strategy in analysis.get("prevention_strategies", []):
            recommendations.append(f"Implement: {strategy}")
        
        # Add model improvements
        for update in analysis.get("model_updates", []):
            recommendations.append(f"Update model: {update}")
        
        return recommendations
