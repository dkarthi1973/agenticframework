"""
sdk_agents/agent_loop.py
MAMP v2 — SDK-native PRAL agent loop.

Plan → Reason → Act → Learn — implemented directly with the Anthropic SDK.
No LangChain. No LangGraph. No CrewAI. One file, ~120 lines.

The loop:
  1. Build initial messages list with system prompt + user task
  2. Call client.messages.create(tools=TOOLS, messages=messages)
  3. If stop_reason == "tool_use" → run tool → append result → goto 2
  4. If stop_reason == "end_turn"  → return final text response
  5. Safety limit: max_iterations to prevent infinite loops

Usage:
    from sdk_agents.agent_loop import run_agent, AgentConfig

    config = AgentConfig(environment="PROD", max_iterations=15)
    result = run_agent("Run a full patch audit for PROD", config)
    print(result.final_text)
"""

from __future__ import annotations
import json, os, time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import anthropic

from sdk_agents.tools import ORCHESTRATOR_TOOLS, dispatch
from sdk_agents.hitl import requires_hitl


# ── Config ────────────────────────────────────────────────────────────────────

@dataclass
class AgentConfig:
    environment:     str   = "DEV"
    model:           str   = "claude-sonnet-4-6"
    max_iterations:  int   = 20
    max_tokens:      int   = 4096
    use_thinking:    bool  = False        # Set True for CRITICAL risk analysis
    thinking_budget: int   = 2000
    stream:          bool  = False        # Stream tokens to stdout during reasoning
    verbose:         bool  = True         # Print tool calls and results


@dataclass
class AgentResult:
    final_text:    str
    tool_calls:    list[dict] = field(default_factory=list)
    iterations:    int        = 0
    scores:        dict       = field(default_factory=dict)
    overall_score: Optional[int]   = None
    overall_level: Optional[str]   = None
    report_path:   Optional[str]   = None
    aborted:       bool            = False


# ── System Prompt ─────────────────────────────────────────────────────────────

def _build_system_prompt(env: str) -> str:
    return f"""You are MAMP — Middleware Patch Intelligence System for enterprise banking.
Your environment: {env}

Your job is to orchestrate a complete middleware patch risk assessment by calling
the available tools in the correct sequence. Follow this workflow:

1. SCAN: Call scan_middleware to get current component state
2. DEPS: Call map_dependencies to build the dependency graph
3. SCORE (call all 5 in logical sequence):
   - score_dependency_risk
   - score_cve_risk
   - score_compliance
   - score_performance_impact
   - score_change_advisory
4. AGGREGATE: Compute overall score as weighted average:
   dependency(30%) + risk(25%) + compliance(20%) + performance(15%) + approval(10%)
5. HITL: For UAT and PROD, call request_human_approval with the overall score.
   For PROD, call it twice: first with approval_tier=L1, then L2.
   If any approval returns decision=ABORT, stop immediately.
6. REPORT: Call generate_report to produce Markdown and PDF output
7. AUDIT: Call write_audit_entry to log the completed assessment

COMPLIANCE RULES (always enforced):
- NEVER skip HITL for UAT or PROD environments
- NEVER proceed after an ABORT decision
- ALWAYS write an audit entry at completion
- Risk levels: CRITICAL(86-100), HIGH(61-85), MEDIUM(31-60), LOW(0-30)

Be concise in your reasoning. Do not explain each step — just execute."""


# ── Message Builders ──────────────────────────────────────────────────────────

def _assistant_block(response: anthropic.types.Message) -> dict:
    """Convert API response to assistant message for history."""
    return {"role": "assistant", "content": response.content}


def _tool_results_block(response: anthropic.types.Message,
                         results: list[tuple[str, str]]) -> dict:
    """Build user message containing all tool_result blocks for one round."""
    content = []
    for tool_use_id, result_json in results:
        content.append({
            "type":        "tool_result",
            "tool_use_id": tool_use_id,
            "content":     result_json,
        })
    return {"role": "user", "content": content}


def _extract_tool_uses(response: anthropic.types.Message) -> list:
    """Pull all tool_use content blocks from a response."""
    return [b for b in response.content if b.type == "tool_use"]


def _extract_text(response: anthropic.types.Message) -> str:
    """Pull all text content blocks from a response, joined."""
    return "\n".join(b.text for b in response.content if b.type == "text")


# ── Core Loop ─────────────────────────────────────────────────────────────────

def run_agent(task: str, config: AgentConfig) -> AgentResult:
    """
    Run the MAMP PRAL agent loop.

    Args:
        task:   Natural language instruction (e.g. "Run full patch audit for PROD")
        config: AgentConfig controlling model, environment, limits

    Returns:
        AgentResult with final text, tool call history, scores, and report path
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY not set. "
            "Set it with: set ANTHROPIC_API_KEY=your-key-here  (Windows)\n"
            "Or run python demo_run.py for the offline demo mode."
        )

    client = anthropic.Anthropic(api_key=api_key)

    # ── Prompt cache: pin system prompt + task context ──
    # cache_control marks blocks eligible for caching.
    # On repeated calls with the same system prompt, Anthropic charges
    # ~10% of normal input token cost for cached blocks.
    system = [
        {
            "type":          "text",
            "text":          _build_system_prompt(config.environment),
            "cache_control": {"type": "ephemeral"},
        }
    ]

    # Initial user message
    messages = [{"role": "user", "content": task}]

    result = AgentResult(final_text="")
    accumulated_scores: dict = {}

    if config.verbose:
        print(f"\n[AGENT] Starting: {task}")
        print(f"[AGENT] Model: {config.model}  |  Env: {config.environment}")
        print(f"[AGENT] Max iterations: {config.max_iterations}")
        print("─" * 60)

    # ── PRAL loop ──
    for iteration in range(config.max_iterations):
        result.iterations = iteration + 1

        # Build request kwargs
        kwargs: dict = {
            "model":      config.model,
            "max_tokens": config.max_tokens,
            "system":     system,
            "tools":      ORCHESTRATOR_TOOLS,
            "messages":   messages,
        }

        if config.use_thinking:
            kwargs["thinking"] = {
                "type":         "enabled",
                "budget_tokens": config.thinking_budget,
            }

        # ── Reason ──
        if config.stream:
            response = _stream_response(client, kwargs, config.verbose)
        else:
            response = client.messages.create(**kwargs)

        # ── Check stop reason ──
        if response.stop_reason == "end_turn":
            result.final_text = _extract_text(response)
            if config.verbose:
                print(f"\n[AGENT] Complete after {result.iterations} iterations")
            break

        if response.stop_reason != "tool_use":
            result.final_text = _extract_text(response)
            if config.verbose:
                print(f"[AGENT] Unexpected stop_reason: {response.stop_reason}")
            break

        # ── Act: execute all tool calls in this round ──
        tool_uses = _extract_tool_uses(response)
        tool_results = []

        for tu in tool_uses:
            tool_name  = tu.name
            tool_input = tu.input

            if config.verbose:
                print(f"[TOOL] → {tool_name}({json.dumps(tool_input)[:80]})")

            result_json = dispatch(tool_name, tool_input)
            tool_results.append((tu.id, result_json))

            # Track tool call history
            result.tool_calls.append({
                "iteration": iteration + 1,
                "tool":      tool_name,
                "input":     tool_input,
                "output":    json.loads(result_json)
            })

            if config.verbose:
                parsed = json.loads(result_json)
                short = str(parsed)[:120]
                print(f"[TOOL] ← {short}")

            # Collect scores as they come in
            parsed = json.loads(result_json)
            if tool_name in ("score_dependency_risk", "score_cve_risk",
                              "score_compliance", "score_performance_impact",
                              "score_change_advisory"):
                key_map = {
                    "score_dependency_risk":    "dependency",
                    "score_cve_risk":           "risk",
                    "score_compliance":         "compliance",
                    "score_performance_impact": "performance",
                    "score_change_advisory":    "approval",
                }
                accumulated_scores[key_map[tool_name]] = parsed

            # Check for ABORT from HITL gate
            if tool_name == "request_human_approval":
                if parsed.get("decision") == "ABORT":
                    result.aborted = True
                    result.final_text = (
                        f"Patch assessment ABORTED by {parsed.get('approver', 'operator')} "
                        f"at {parsed.get('timestamp', 'unknown time')}."
                    )
                    if config.verbose:
                        print("[AGENT] ABORTED by operator")
                    return result

            # Extract report path
            if tool_name == "generate_report" and "output" in parsed:
                result.report_path = parsed.get("output")

        # ── Learn: append assistant response + all tool results ──
        messages.append(_assistant_block(response))
        messages.append(_tool_results_block(response, tool_results))

    else:
        # Hit max_iterations
        if config.verbose:
            print(f"[AGENT] Max iterations ({config.max_iterations}) reached")

    # Finalise scores
    if accumulated_scores:
        result.scores = accumulated_scores
        _save_scores(accumulated_scores, config.environment)
        # Compute weighted overall
        weights = {"dependency": 0.30, "risk": 0.25, "compliance": 0.20,
                   "performance": 0.15, "approval": 0.10}
        total = sum(accumulated_scores.get(k, {}).get("score", 0) * w
                    for k, w in weights.items())
        result.overall_score = round(total)
        result.overall_level = (
            "CRITICAL" if result.overall_score >= 86 else
            "HIGH"     if result.overall_score >= 61 else
            "MEDIUM"   if result.overall_score >= 31 else "LOW"
        )

    return result


def _save_scores(scores: dict, env: str) -> None:
    """Persist aggregated agent scores to workspace."""
    import datetime as _dt
    scores["_metadata"] = {
        "generated_at": _dt.datetime.now().isoformat(),
        "environment":  env,
    }
    Path("workspace").mkdir(exist_ok=True)
    with open("workspace/agent_scores.json", "w") as f:
        json.dump(scores, f, indent=2, default=str)


def _stream_response(client: anthropic.Anthropic,
                      kwargs: dict,
                      verbose: bool) -> anthropic.types.Message:
    """Stream tokens to stdout and return the completed Message."""
    with client.messages.stream(**kwargs) as stream:
        if verbose:
            for text in stream.text_stream:
                print(text, end="", flush=True)
        return stream.get_final_message()
