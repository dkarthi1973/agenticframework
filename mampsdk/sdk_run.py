#!/usr/bin/env python3
"""
sdk_run.py — MAMP v2 SDK-native Runner
Multi-Agent Middleware Automation Platform

The SDK-native entry point. Uses the Anthropic Python SDK directly —
no LangChain, no LangGraph, no CrewAI.

Two modes:
  --mode agent     Full orchestrator agent loop (requires ANTHROPIC_API_KEY)
  --mode parallel  Parallel specialist agents via Batch API or asyncio
  --mode demo      Offline demo (same as demo_run.py — no API key needed)

Usage:
    set ANTHROPIC_API_KEY=sk-ant-...            (Windows)
    export ANTHROPIC_API_KEY=sk-ant-...         (Linux/Mac)

    python sdk_run.py --env PROD                             # orchestrator agent
    python sdk_run.py --env PROD --mode parallel             # Batch API parallel
    python sdk_run.py --env PROD --mode parallel --async     # asyncio parallel
    python sdk_run.py --env DEV  --mode demo                 # offline demo
    python sdk_run.py --env PROD --stream                    # stream tokens to console
    python sdk_run.py --env PROD --thinking                  # enable extended thinking

Author: Karthi | Banking IT & Middleware Automation | MAMP v2
"""

import argparse, asyncio, json, sys, os, datetime
from pathlib import Path


def _check_api_key() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def run_agent_mode(env: str, stream: bool, thinking: bool) -> int:
    from sdk_agents.agent_loop import run_agent, AgentConfig
    config = AgentConfig(
        environment=env,
        stream=stream,
        use_thinking=thinking,
        verbose=True,
    )
    task = (
        f"Run a complete middleware patch risk audit for the {env} environment. "
        f"Scan all components, assess risk across all 5 dimensions, "
        f"{'request required approvals, ' if env in ('UAT','PROD') else ''}"
        f"generate the executive report, and write the audit trail entry."
    )
    result = run_agent(task, config)
    _print_summary(result, env)
    return 0 if not result.aborted else 1


def run_parallel_batch(env: str) -> int:
    import subprocess
    # First run the scan
    print(f"[MAMP] Scanning {env}...")
    r = subprocess.run(
        [sys.executable, "scripts/scan_middleware.py",
         "--env", env, "--mode", "demo",
         "--output", "workspace/current_state.json"],
        capture_output=True, text=True
    )
    if r.returncode != 0:
        print(f"[ERROR] Scan failed: {r.stderr[:200]}")
        return 1
    print(r.stdout)

    # Run dependency map
    r2 = subprocess.run(
        [sys.executable, "scripts/check_dependencies.py",
         "--input", "workspace/current_state.json",
         "--output", "workspace/dependencies.json"],
        capture_output=True, text=True
    )
    if r2.returncode != 0:
        print(f"[ERROR] Deps failed: {r2.stderr[:200]}")
        return 1

    # Load state for agent context
    with open("workspace/current_state.json") as f:
        state = json.load(f)
    state_json = json.dumps(state, indent=2)

    from sdk_agents.parallel_agents import run_parallel_agents_batch, save_parallel_scores
    scores = run_parallel_agents_batch(env=env, state_json=state_json)
    path = save_parallel_scores(scores, env)
    print(f"\n[MAMP] Scores saved: {path}")

    # Generate report
    r3 = subprocess.run(
        [sys.executable, "scripts/generate_report.py",
         "--env", env, "--format", "both",
         "--input", "workspace/current_state.json",
         "--scores", "workspace/agent_scores.json"],
        capture_output=True, text=True
    )
    print(r3.stdout)
    return 0


def run_parallel_async(env: str) -> int:
    import subprocess

    r = subprocess.run(
        [sys.executable, "scripts/scan_middleware.py",
         "--env", env, "--mode", "demo",
         "--output", "workspace/current_state.json"],
        capture_output=True, text=True
    )
    print(r.stdout)

    with open("workspace/current_state.json") as f:
        state = json.load(f)
    state_json = json.dumps(state, indent=2)

    from sdk_agents.parallel_agents import run_parallel_agents_async, save_parallel_scores

    scores = asyncio.run(run_parallel_agents_async(env=env, state_json=state_json))
    path = save_parallel_scores(scores, env)
    print(f"\n[MAMP] Scores saved: {path}")
    return 0


def run_demo_mode(env: str) -> int:
    print("[MAMP] Demo mode — no API key required")
    print("[MAMP] Runs the full Python pipeline with simulated agent scores")
    print("[MAMP] To use real Claude agents, set ANTHROPIC_API_KEY\n")
    r = __import__("subprocess").run(
        [sys.executable, "demo_run.py", "--env", env],
        text=True
    )
    return r.returncode


def _print_summary(result, env: str) -> None:
    print("\n" + "═" * 60)
    print(f"  MAMP PATCH AUDIT COMPLETE — {env}")
    print("═" * 60)
    if result.overall_score is not None:
        print(f"  Overall Risk Score : {result.overall_score}/100 [{result.overall_level}]")
    if result.scores:
        dims = [
            ("Dependency",   "dependency"),
            ("CVE Risk",     "risk"),
            ("Compliance",   "compliance"),
            ("Performance",  "performance"),
            ("Approval",     "approval"),
        ]
        for label, key in dims:
            ag = result.scores.get(key, {})
            if ag:
                print(f"  {label:<14} : {ag.get('score',0):>3}/100  [{ag.get('level','?')}]")
    print(f"  Iterations        : {result.iterations}")
    if result.report_path:
        print(f"  Report            : {result.report_path}")
    if result.aborted:
        print("  Status            : ABORTED by operator")
    else:
        print("  Status            : COMPLETED")
    print("═" * 60)

    # List workspace files
    ws = Path("workspace")
    if ws.exists():
        files = sorted(ws.glob("*"))
        if files:
            print("\n  Files in workspace/:")
            for f in files:
                sz = f.stat().st_size // 1024
                print(f"    {f.name:<45} ({sz:>3} KB)")
    print()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="MAMP v2 SDK-native Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python sdk_run.py --env PROD                   # Full orchestrator agent (needs API key)
  python sdk_run.py --env PROD --mode parallel   # Batch API parallel (needs API key)
  python sdk_run.py --env PROD --mode async      # asyncio parallel (needs API key)
  python sdk_run.py --env DEV  --mode demo       # Offline demo (no API key)
  python sdk_run.py --env PROD --stream          # Stream tokens to console
  python sdk_run.py --env PROD --thinking        # Enable extended thinking
        """
    )
    parser.add_argument("--env",  default="DEV",
                        choices=["DEV","SIT","UAT","PROD"])
    parser.add_argument("--mode", default="agent",
                        choices=["agent","parallel","async","demo"],
                        help="Execution mode (default: agent)")
    parser.add_argument("--stream",   action="store_true",
                        help="Stream model tokens to console")
    parser.add_argument("--thinking", action="store_true",
                        help="Enable extended thinking for complex analysis")
    parser.add_argument("--no-pdf",   action="store_true",
                        help="Skip PDF generation")

    args = parser.parse_args()

    Path("workspace").mkdir(exist_ok=True)

    print(f"""
╔══════════════════════════════════════════════════════════╗
║        MAMP v2 — SDK-native Agent Runner                 ║
║   Multi-Agent Middleware Automation Platform             ║
╚══════════════════════════════════════════════════════════╝
  Environment : {args.env}
  Mode        : {args.mode}
  API Key     : {"SET" if _check_api_key() else "NOT SET — use --mode demo"}
""")

    if args.mode == "demo":
        return run_demo_mode(args.env)

    if not _check_api_key():
        print("[ERROR] ANTHROPIC_API_KEY not set.")
        print("[INFO]  Run:  python sdk_run.py --env DEV --mode demo  (no key needed)")
        print("[INFO]  Or set ANTHROPIC_API_KEY and retry.")
        return 1

    if args.mode == "agent":
        return run_agent_mode(args.env, args.stream, args.thinking)
    elif args.mode == "parallel":
        return run_parallel_batch(args.env)
    elif args.mode == "async":
        return run_parallel_async(args.env)

    return 0


if __name__ == "__main__":
    sys.exit(main())
