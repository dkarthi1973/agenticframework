"""
sdk_agents/parallel_agents.py
MAMP v2 — SDK-native parallel agent execution.

Two production patterns for running the 5 MAMP subagents simultaneously:

Pattern A: Anthropic Batch API
  - True async parallelism, 50% cost reduction
  - Best for: nightly scheduled runs, CI pipelines, non-interactive use
  - All 5 agents launched in one API call, results polled until complete

Pattern B: asyncio.gather() with streaming
  - Real-time parallel, first results in ~1s
  - Best for: interactive CLI, Streamlit dashboard, FastAPI endpoint
  - Each agent streams tokens concurrently

Usage:
    from sdk_agents.parallel_agents import run_parallel_agents_batch
    from sdk_agents.parallel_agents import run_parallel_agents_async

    # Pattern A: Batch API (preferred for scheduled/CI use)
    scores = run_parallel_agents_batch(env="PROD", state_json=state_json)

    # Pattern B: asyncio (preferred for interactive use)
    import asyncio
    scores = asyncio.run(run_parallel_agents_async(env="PROD", state_json=state_json))
"""

from __future__ import annotations
import json, os, time, asyncio
from pathlib import Path
import anthropic


# ── Specialist Agent Prompts ──────────────────────────────────────────────────

def _specialist_system(role: str) -> str:
    """Shared base system prompt for all 5 specialist agents."""
    return (
        f"You are the MAMP {role} specialist agent. "
        "Analyse the middleware state provided and return ONLY a valid JSON object "
        "with exactly these keys: score (integer 0-100), level (CRITICAL/HIGH/MEDIUM/LOW), "
        "findings (string), top_risks (array of strings). "
        "Do not include any text outside the JSON object. No markdown fences."
    )


AGENT_PROMPTS = {
    "dependency": {
        "system": _specialist_system("dependency chain analysis"),
        "task": (
            "Analyse dependency chains, circular dependencies, shared libraries, "
            "and single points of failure. Score dependency risk 0-100. "
            "Higher score = more dangerous to patch now."
        ),
    },
    "risk": {
        "system": _specialist_system("CVE and version risk"),
        "task": (
            "Analyse CVE severity (CVSS scores), version currency gaps, "
            "exploit availability, and end-of-life status. Score CVE risk 0-100. "
            "Weigh CVSS >=9.0 most heavily."
        ),
    },
    "compliance": {
        "system": _specialist_system("banking compliance"),
        "task": (
            "Assess RBI IT Framework SLA compliance (30-day critical, 45-day high), "
            "PCI-DSS scope, CAB requirements, and change management gaps. "
            "Score compliance risk 0-100."
        ),
    },
    "performance": {
        "system": _specialist_system("performance impact"),
        "task": (
            "Estimate service downtime per component type, JVM tuning requirements, "
            "AppDynamics agent compatibility, and session impact. "
            "Score performance risk 0-100."
        ),
    },
    "approval": {
        "system": _specialist_system("change advisory"),
        "task": (
            "Assess RFC requirements, CAB approval needs, SoD compliance, "
            "rollback plan readiness, and pre-patch checklist completeness. "
            "Score governance risk 0-100."
        ),
    },
}

WEIGHTS = {
    "dependency": 0.30,
    "risk":       0.25,
    "compliance": 0.20,
    "performance": 0.15,
    "approval":   0.10,
}


# ── Shared Context Builder ────────────────────────────────────────────────────

def _build_context_block(state_json: str) -> dict:
    """
    Build a prompt-cached content block containing the middleware state.
    All 5 parallel agents share this block — it is charged only once.
    """
    return {
        "type":          "text",
        "text":          f"MIDDLEWARE STATE:\n{state_json[:6000]}",
        "cache_control": {"type": "ephemeral"},
    }


def _parse_score_response(text: str, agent_key: str) -> dict:
    """Parse JSON score from agent response, with fallback."""
    clean = text.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
    try:
        data = json.loads(clean)
        score = int(data.get("score", 0))
        score = max(0, min(100, score))
        level = _level(score)
        return {
            "score":    score,
            "level":    level,
            "findings": data.get("findings", ""),
            "top_risks": data.get("top_risks", []),
        }
    except (json.JSONDecodeError, ValueError, TypeError):
        return {"score": 50, "level": "MEDIUM",
                "findings": f"Parse error from {agent_key}: {text[:200]}",
                "top_risks": []}


def _level(score: int) -> str:
    if score >= 86: return "CRITICAL"
    if score >= 61: return "HIGH"
    if score >= 31: return "MEDIUM"
    return "LOW"


# ── Pattern A: Batch API ──────────────────────────────────────────────────────

def run_parallel_agents_batch(
    env: str,
    state_json: str,
    model: str = "claude-sonnet-4-6",
    max_poll_seconds: int = 300,
    poll_interval: int = 5,
) -> dict:
    """
    Launch all 5 specialist agents simultaneously via the Batch API.

    - 50% cost reduction vs sequential calls
    - True async — no waiting between agents
    - Results available when all 5 complete

    Returns:
        dict with keys: dependency, risk, compliance, performance, approval,
                        overall_score, overall_level
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError("ANTHROPIC_API_KEY not set")

    client = anthropic.Anthropic(api_key=api_key)
    context_block = _build_context_block(state_json)

    # Build one request per specialist agent
    requests = []
    for agent_key, prompts in AGENT_PROMPTS.items():
        requests.append(
            anthropic.types.message_create_params.MessageCreateParamsNonStreaming(
                model=model,
                max_tokens=800,
                system=[
                    {"type": "text", "text": prompts["system"],
                     "cache_control": {"type": "ephemeral"}},
                    context_block,
                ],
                messages=[{
                    "role": "user",
                    "content": f"Environment: {env}\n\n{prompts['task']}"
                }],
            )
        )

    # Submit batch — all 5 launch simultaneously
    print(f"[BATCH] Launching 5 parallel agents for {env}...")
    batch = client.beta.messages.batches.create(requests=requests)
    batch_id = batch.id
    print(f"[BATCH] Batch ID: {batch_id}")

    # Poll until complete
    start = time.time()
    while True:
        status = client.beta.messages.batches.retrieve(batch_id)
        counts = status.request_counts
        print(f"[BATCH] Processing: {counts.processing} remaining "
              f"| succeeded: {counts.succeeded} | "
              f"elapsed: {int(time.time()-start)}s")

        if status.processing_status == "ended":
            break

        if time.time() - start > max_poll_seconds:
            raise TimeoutError(f"Batch {batch_id} did not complete in {max_poll_seconds}s")

        time.sleep(poll_interval)

    # Collect results in agent key order
    agent_keys = list(AGENT_PROMPTS.keys())
    scores: dict[str, dict] = {}

    for i, result in enumerate(client.beta.messages.batches.results(batch_id)):
        agent_key = agent_keys[i] if i < len(agent_keys) else f"agent_{i}"
        if result.result.type == "succeeded":
            text = "".join(
                b.text for b in result.result.message.content
                if hasattr(b, "text")
            )
            scores[agent_key] = _parse_score_response(text, agent_key)
            print(f"[BATCH] {agent_key}: {scores[agent_key]['score']}/100 "
                  f"[{scores[agent_key]['level']}]")
        else:
            print(f"[BATCH] {agent_key}: FAILED — using fallback score")
            scores[agent_key] = {"score": 50, "level": "MEDIUM",
                                  "findings": "Agent failed", "top_risks": []}

    # Compute overall
    overall = round(sum(scores.get(k, {}).get("score", 0) * w
                        for k, w in WEIGHTS.items()))
    scores["overall_score"] = overall
    scores["overall_level"] = _level(overall)

    print(f"\n[BATCH] ══ Overall Risk Score: {overall}/100 [{_level(overall)}] ══")
    return scores


# ── Pattern B: asyncio.gather() ───────────────────────────────────────────────

async def _run_single_agent_async(
    client: anthropic.AsyncAnthropic,
    agent_key: str,
    env: str,
    context_block: dict,
    model: str,
) -> tuple[str, dict]:
    """Run one specialist agent asynchronously."""
    prompts = AGENT_PROMPTS[agent_key]
    response = await client.messages.create(
        model=model,
        max_tokens=800,
        system=[
            {"type": "text", "text": prompts["system"],
             "cache_control": {"type": "ephemeral"}},
            context_block,
        ],
        messages=[{
            "role": "user",
            "content": f"Environment: {env}\n\n{prompts['task']}"
        }],
    )
    text = "".join(b.text for b in response.content if hasattr(b, "text"))
    score = _parse_score_response(text, agent_key)
    return agent_key, score


async def run_parallel_agents_async(
    env: str,
    state_json: str,
    model: str = "claude-sonnet-4-6",
) -> dict:
    """
    Launch all 5 specialist agents simultaneously via asyncio.gather().

    - Concurrent API calls in same event loop
    - Faster for interactive/streaming use cases
    - Each agent starts immediately without waiting for others

    Returns:
        dict with keys: dependency, risk, compliance, performance, approval,
                        overall_score, overall_level
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError("ANTHROPIC_API_KEY not set")

    client = anthropic.AsyncAnthropic(api_key=api_key)
    context_block = _build_context_block(state_json)

    print(f"[ASYNC] Launching 5 parallel agents for {env}...")

    # All 5 launch simultaneously — none waits for any other
    tasks = [
        _run_single_agent_async(client, key, env, context_block, model)
        for key in AGENT_PROMPTS
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    scores: dict[str, dict] = {}
    for result in results:
        if isinstance(result, Exception):
            print(f"[ASYNC] Agent error: {result}")
            continue
        agent_key, score = result
        scores[agent_key] = score
        print(f"[ASYNC] {agent_key}: {score['score']}/100 [{score['level']}]")

    overall = round(sum(scores.get(k, {}).get("score", 0) * w
                        for k, w in WEIGHTS.items()))
    scores["overall_score"] = overall
    scores["overall_level"] = _level(overall)

    print(f"\n[ASYNC] ══ Overall Risk Score: {overall}/100 [{_level(overall)}] ══")
    return scores


# ── Shared Helper: save scores ────────────────────────────────────────────────

def save_parallel_scores(scores: dict, env: str) -> str:
    """Write parallel agent scores to workspace/agent_scores.json."""
    import datetime as _dt
    scores["_metadata"] = {
        "generated_at": _dt.datetime.now().isoformat(),
        "environment":  env,
        "source":       "parallel_agents"
    }
    Path("workspace").mkdir(exist_ok=True)
    path = "workspace/agent_scores.json"
    with open(path, "w") as f:
        json.dump(scores, f, indent=2, default=str)
    return path
