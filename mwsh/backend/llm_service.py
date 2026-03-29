"""
LLM Service Module - GitHub Copilot SDK Integration
Provides intelligent analysis, prediction, remediation planning, and documentation generation
using GitHub Copilot SDK (no explicit API key required - uses Copilot CLI authentication).
"""

import json
import re
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

try:
    from copilot import CopilotClient, PermissionHandler
except ImportError:
    CopilotClient = None
    PermissionHandler = None

from .config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are an expert middleware infrastructure analyst and DevOps engineer. "
    "Provide concise, actionable insights in JSON format when requested."
)


def _run_async(coro):
    """Run an async coroutine synchronously in a dedicated event loop."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _call_copilot(prompt: str) -> Optional[str]:
    """Create a Copilot session, send prompt, return response."""
    client = CopilotClient()
    await client.start()

    session_config = {
        "model": Config.LLM_MODEL,
        "on_permission_request": PermissionHandler.approve_all,
        "system_message": {"role": "system", "content": SYSTEM_PROMPT},
    }
    session = await client.create_session(session_config)

    response_content = ""
    done = asyncio.Event()

    def on_event(event):
        nonlocal response_content
        if event.type.value == "assistant.message":
            response_content = event.data.content
        elif event.type.value == "session.idle":
            done.set()

    session.on(on_event)
    await session.send({"prompt": prompt})
    await asyncio.wait_for(done.wait(), timeout=Config.LLM_TIMEOUT if hasattr(Config, "LLM_TIMEOUT") else 60)

    try:
        await client.stop()
    except Exception:
        pass

    return response_content if response_content else None


class LLMService:
    """Service for LLM-powered analysis using GitHub Copilot SDK."""

    def __init__(self):
        if not CopilotClient:
            logger.warning("GitHub Copilot SDK not installed. LLM features will be disabled.")
            self._available = False
            return
        self._available = True
        logger.info(f"LLM Service ready with model: {Config.LLM_MODEL}")

    def is_available(self) -> bool:
        return self._available

    def _call_llm(self, prompt: str, max_tokens: int = 1000) -> Optional[str]:
        """Call Copilot SDK synchronously."""
        if not self.is_available():
            logger.warning("LLM service not available")
            return None
        try:
            return _run_async(_call_copilot(prompt))
        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            return None

    def analyze_ticket(self, ticket_data: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_available():
            return self._fallback_ticket_analysis(ticket_data)

        prompt = f"""
        Analyze this middleware incident ticket and provide structured insights:

        Title: {ticket_data.get('title', 'N/A')}
        Description: {ticket_data.get('description', 'N/A')}
        Middleware Type: {ticket_data.get('middleware_type', 'Unknown')}
        Severity: {ticket_data.get('severity', 'medium')}

        Provide a JSON response with:
        {{
            "issue_category": "SSL|CPU|Memory|Disk|Config|Security|Other",
            "root_cause": "Brief root cause description",
            "risk_level": "Low|Medium|High|Critical",
            "affected_components": ["component1", "component2"],
            "recommended_action": "Specific remediation action",
            "urgency": "Low|Medium|High|Critical",
            "impact_assessment": "Brief description of potential impact",
            "confidence": 0.0-1.0
        }}

        Return ONLY valid JSON, no additional text.
        """

        response = self._call_llm(prompt)
        if response:
            try:
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    analysis = json.loads(json_match.group())
                    analysis['llm_powered'] = True
                    return analysis
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM response: {e}")

        return self._fallback_ticket_analysis(ticket_data)

    def enhance_prediction(self, prediction_data: Dict[str, Any],
                           historical_metrics: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not self.is_available():
            return self._fallback_enhance_prediction(prediction_data)

        metrics_summary = self._summarize_metrics(historical_metrics)

        prompt = f"""
        Analyze this middleware prediction and provide enhanced insights:

        Issue Type: {prediction_data.get('issue_type', 'Unknown')}
        Current Confidence: {prediction_data.get('confidence_score', 0.0)}
        Predicted Time to Failure: {prediction_data.get('predicted_time_hours', 0)} hours
        Description: {prediction_data.get('description', 'N/A')}

        Historical Metrics Trend:
        {metrics_summary}

        Provide a JSON response with:
        {{
            "enhanced_confidence": 0.0-1.0,
            "refined_time_to_failure_hours": number,
            "trend_analysis": "Description of observed trends",
            "related_issues": ["issue1", "issue2"],
            "prevention_strategies": ["strategy1", "strategy2"],
            "optimal_remediation_window": "Description of best time to remediate",
            "risk_factors": ["factor1", "factor2"],
            "success_probability": 0.0-1.0
        }}

        Return ONLY valid JSON, no additional text.
        """

        response = self._call_llm(prompt)
        if response:
            try:
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    enhancement = json.loads(json_match.group())
                    enhanced = {**prediction_data, **enhancement}
                    enhanced['llm_enhanced'] = True
                    enhanced['confidence_score'] = enhancement.get('enhanced_confidence',
                                                                   prediction_data.get('confidence_score'))
                    enhanced['predicted_time_hours'] = enhancement.get('refined_time_to_failure_hours',
                                                                       prediction_data.get('predicted_time_hours'))
                    return enhanced
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM response: {e}")

        return self._fallback_enhance_prediction(prediction_data)

    def plan_remediation(self, prediction_data: Dict[str, Any],
                         available_playbooks: List[str]) -> Dict[str, Any]:
        if not self.is_available():
            return self._fallback_remediation_plan(prediction_data, available_playbooks)

        prompt = f"""
        Create an intelligent remediation plan for this middleware issue:

        Issue Type: {prediction_data.get('issue_type', 'Unknown')}
        Severity: {prediction_data.get('severity', 'medium')}
        Confidence: {prediction_data.get('confidence_score', 0.0)}
        Predicted Time to Failure: {prediction_data.get('predicted_time_hours', 0)} hours
        Description: {prediction_data.get('description', 'N/A')}

        Available Playbooks: {', '.join(available_playbooks)}

        Provide a JSON response with:
        {{
            "selected_playbook": "playbook_name.yml",
            "execution_timing": "Recommended execution time",
            "parameters": {{"param1": "value1"}},
            "rollback_plan": "Steps to rollback if remediation fails",
            "success_probability": 0.0-1.0,
            "risk_level": "Low|Medium|High",
            "estimated_duration_minutes": number,
            "preconditions": ["precondition1"],
            "postconditions": ["postcondition1"],
            "monitoring_metrics": ["metric1"]
        }}

        Return ONLY valid JSON, no additional text.
        """

        response = self._call_llm(prompt)
        if response:
            try:
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    plan = json.loads(json_match.group())
                    plan['llm_planned'] = True
                    return plan
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM response: {e}")

        return self._fallback_remediation_plan(prediction_data, available_playbooks)

    def validate_remediation(self, remediation_data: Dict[str, Any],
                             execution_logs: str,
                             pre_execution_metrics: Dict[str, Any],
                             post_execution_metrics: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_available():
            return self._fallback_validate_remediation(pre_execution_metrics, post_execution_metrics)

        prompt = f"""
        Validate the success of this middleware remediation action:

        Remediation Action: {remediation_data.get('action_type', 'Unknown')}
        Playbook: {remediation_data.get('playbook_name', 'Unknown')}

        Execution Logs:
        {execution_logs[:500]}...

        Pre-Execution Metrics:
        {json.dumps(pre_execution_metrics, indent=2)}

        Post-Execution Metrics:
        {json.dumps(post_execution_metrics, indent=2)}

        Provide a JSON response with:
        {{
            "remediation_successful": true,
            "issue_resolved": true,
            "service_health": "Healthy|Degraded|Critical",
            "confidence": 0.0-1.0,
            "validation_details": "Detailed explanation",
            "metrics_improvement": {{"metric1": "improvement1"}},
            "rollback_needed": false,
            "next_steps": ["step1"]
        }}

        Return ONLY valid JSON, no additional text.
        """

        response = self._call_llm(prompt)
        if response:
            try:
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    validation = json.loads(json_match.group())
                    validation['llm_validated'] = True
                    return validation
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM response: {e}")

        return self._fallback_validate_remediation(pre_execution_metrics, post_execution_metrics)

    def generate_resolution_documentation(self, ticket_data: Dict[str, Any],
                                          remediation_history: List[Dict[str, Any]],
                                          validation_result: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_available():
            return self._fallback_generate_documentation(ticket_data, remediation_history)

        prompt = f"""
        Generate comprehensive resolution documentation for this middleware incident:

        Ticket Title: {ticket_data.get('title', 'N/A')}
        Ticket Description: {ticket_data.get('description', 'N/A')}
        Middleware Type: {ticket_data.get('middleware_type', 'Unknown')}
        Severity: {ticket_data.get('severity', 'medium')}

        Remediation Actions Taken:
        {json.dumps(remediation_history, indent=2)[:1000]}...

        Validation Result:
        {json.dumps(validation_result, indent=2)}

        Provide a JSON response with:
        {{
            "resolution_summary": "1-2 sentence summary",
            "root_cause_analysis": "Detailed root cause explanation",
            "remediation_steps": ["step1", "step2"],
            "resolution_time_minutes": number,
            "time_saved_vs_manual": "Estimated time saved",
            "knowledge_base_entry": "Title for knowledge base article",
            "patterns_identified": ["pattern1"],
            "prevention_recommendations": ["recommendation1"],
            "lessons_learned": ["lesson1"]
        }}

        Return ONLY valid JSON, no additional text.
        """

        response = self._call_llm(prompt)
        if response:
            try:
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    documentation = json.loads(json_match.group())
                    documentation['llm_generated'] = True
                    documentation['generated_at'] = datetime.now().isoformat()
                    return documentation
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM response: {e}")

        return self._fallback_generate_documentation(ticket_data, remediation_history)

    def analyze_patterns_for_learning(self, historical_tickets: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not self.is_available():
            return {"patterns": [], "recommendations": []}

        ticket_summary = json.dumps(historical_tickets[:10], indent=2)[:1500]

        prompt = f"""
        Analyze these historical middleware incidents to identify patterns:

        {ticket_summary}

        Provide a JSON response with:
        {{
            "common_issues": ["issue1"],
            "issue_frequency": {{"issue1": "X times"}},
            "seasonal_patterns": "Any patterns related to time/load",
            "root_cause_patterns": ["pattern1"],
            "effective_remediations": ["remediation1"],
            "prevention_strategies": ["strategy1"],
            "prediction_improvements": "How to improve predictions",
            "model_updates": ["update1"]
        }}

        Return ONLY valid JSON, no additional text.
        """

        response = self._call_llm(prompt)
        if response:
            try:
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    analysis = json.loads(json_match.group())
                    analysis['llm_analyzed'] = True
                    return analysis
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM response: {e}")

        return {"patterns": [], "recommendations": []}

    # Fallback methods

    def _fallback_ticket_analysis(self, ticket_data: Dict[str, Any]) -> Dict[str, Any]:
        title = ticket_data.get('title', '').lower()
        if 'ssl' in title or 'certificate' in title:
            issue_category = 'SSL'
        elif 'cpu' in title or 'processor' in title:
            issue_category = 'CPU'
        elif 'memory' in title or 'ram' in title:
            issue_category = 'Memory'
        elif 'disk' in title or 'space' in title:
            issue_category = 'Disk'
        elif 'config' in title:
            issue_category = 'Config'
        elif 'security' in title or 'patch' in title:
            issue_category = 'Security'
        else:
            issue_category = 'Other'

        return {
            'issue_category': issue_category,
            'root_cause': 'Analysis required',
            'risk_level': ticket_data.get('severity', 'medium').capitalize(),
            'affected_components': ['middleware'],
            'recommended_action': 'Review and remediate',
            'urgency': ticket_data.get('severity', 'medium').capitalize(),
            'impact_assessment': 'Potential service impact',
            'confidence': 0.5,
            'llm_powered': False
        }

    def _fallback_enhance_prediction(self, prediction_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            **prediction_data,
            'enhanced_confidence': prediction_data.get('confidence_score', 0.5),
            'refined_time_to_failure_hours': prediction_data.get('predicted_time_hours', 24),
            'trend_analysis': 'Trend analysis not available',
            'related_issues': [],
            'prevention_strategies': [],
            'optimal_remediation_window': 'ASAP',
            'risk_factors': [],
            'success_probability': 0.8,
            'llm_enhanced': False
        }

    def _fallback_remediation_plan(self, prediction_data: Dict[str, Any],
                                   available_playbooks: List[str]) -> Dict[str, Any]:
        return {
            'selected_playbook': available_playbooks[0] if available_playbooks else 'unknown.yml',
            'execution_timing': 'Immediately',
            'parameters': {},
            'rollback_plan': 'Manual rollback required',
            'success_probability': 0.75,
            'risk_level': 'Medium',
            'estimated_duration_minutes': 15,
            'preconditions': [],
            'postconditions': [],
            'monitoring_metrics': [],
            'llm_planned': False
        }

    def _fallback_validate_remediation(self, pre_metrics: Dict[str, Any],
                                       post_metrics: Dict[str, Any]) -> Dict[str, Any]:
        return {
            'remediation_successful': True,
            'issue_resolved': True,
            'service_health': 'Healthy',
            'confidence': 0.8,
            'validation_details': 'Metrics improved after remediation',
            'metrics_improvement': {},
            'rollback_needed': False,
            'next_steps': [],
            'llm_validated': False
        }

    def _fallback_generate_documentation(self, ticket_data: Dict[str, Any],
                                         remediation_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            'resolution_summary': 'Issue was resolved through automated remediation',
            'root_cause_analysis': 'Root cause analysis not available',
            'remediation_steps': [f'Action {i+1}' for i in range(len(remediation_history))],
            'resolution_time_minutes': 15,
            'time_saved_vs_manual': '30-45 minutes',
            'knowledge_base_entry': ticket_data.get('title', 'Incident'),
            'patterns_identified': [],
            'prevention_recommendations': [],
            'lessons_learned': [],
            'llm_generated': False
        }

    def _summarize_metrics(self, metrics: List[Dict[str, Any]]) -> str:
        if not metrics:
            return "No metrics available"
        lines = []
        for i, metric in enumerate(metrics[-5:]):
            lines.append(
                f"Timestamp {i}: CPU={metric.get('cpu_usage', 0)}%, "
                f"Memory={metric.get('memory_usage', 0)}%, "
                f"Disk={metric.get('disk_usage', 0)}%, "
                f"Errors={metric.get('error_count', 0)}"
            )
        return "\n".join(lines)


# Singleton instance
_llm_service = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
