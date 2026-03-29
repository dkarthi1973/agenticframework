#!/usr/bin/env python3
"""
check_dependencies.py — Middleware Dependency Mapper
MAMP: Multi-Agent Middleware Automation Platform

Reads current_state.json and builds a dependency graph showing:
  - Which components depend on which other components
  - Circular dependency detection
  - Patch ordering recommendations
  - Blast radius calculation for each component

Usage:
  python scripts/check_dependencies.py --input workspace/current_state.json --output workspace/dependencies.json

Author: Karthi | Banking IT & Middleware Automation
"""

import argparse
import json
import sys
from pathlib import Path
from collections import defaultdict, deque
from typing import Optional


# ─── Component Dependency Rules ────────────────────────────────────────────────
# These rules define the general dependency model for banking middleware stacks.
# In production, override with actual config discovery.

COMPONENT_TYPE_DEPENDENCIES = {
    # Format: component_type -> list of component_types it depends on
    "apache": [],                           # Apache is the front-door; no middleware deps
    "tomcat": ["apache"],                   # Tomcat sits behind Apache
    "websphere": ["apache"],                # WebSphere sits behind Apache
    "weblogic": ["apache"],                 # WebLogic sits behind Apache
    "documentum": ["apache", "websphere"],  # Documentum depends on WebSphere/Apache
    "abinitio": ["websphere", "weblogic"],  # Ab Initio connects to App Servers
    "mq": [],                               # MQ is independent (messaging backbone)
}

# JDK shared library dependencies
JDK_SHARED_TYPES = ["tomcat", "websphere", "weblogic", "documentum", "abinitio"]


def build_dependency_graph(components: list[dict]) -> dict:
    """
    Build a full dependency graph from component list.
    Returns a dict with both forward and reverse dependency maps.
    """
    # Build lookup: name -> component
    comp_by_name = {c["name"]: c for c in components}
    comp_by_type = defaultdict(list)
    for c in components:
        comp_by_type[c["component_type"]].append(c["name"])
    
    # Build dependency edges based on:
    # 1. Component type hierarchy rules
    # 2. connected_apps cross-reference
    # 3. Same JDK version grouping
    
    depends_on = defaultdict(list)      # comp -> list of comps it depends on
    depended_on_by = defaultdict(list)  # comp -> list of comps that depend on it
    
    for comp in components:
        name = comp["name"]
        ctype = comp["component_type"]
        
        # Type-based dependencies
        for dep_type in COMPONENT_TYPE_DEPENDENCIES.get(ctype, []):
            for dep_name in comp_by_type.get(dep_type, []):
                if dep_name != name:
                    depends_on[name].append(dep_name)
                    depended_on_by[dep_name].append(name)
        
        # JDK shared library grouping
        if ctype in JDK_SHARED_TYPES and comp.get("jdk_version"):
            jdk_ver = comp["jdk_version"]
            for other in components:
                if (other["name"] != name and
                    other.get("jdk_version") == jdk_ver and
                    other["component_type"] in JDK_SHARED_TYPES):
                    if other["name"] not in depends_on[name]:
                        depends_on[name].append(f"[shared-jdk:{jdk_ver}] {other['name']}")
        
        # Cluster peer dependencies
        if comp.get("is_clustered") and comp.get("cluster_members"):
            for member in comp["cluster_members"]:
                if member != name and member in comp_by_name:
                    if member not in depends_on[name]:
                        depends_on[name].append(member)
                        depended_on_by[member].append(name)
    
    return {
        "depends_on": dict(depends_on),
        "depended_on_by": dict(depended_on_by)
    }


def detect_circular_dependencies(depends_on: dict) -> list[list]:
    """
    Detect circular dependencies using DFS.
    Returns list of cycles found.
    """
    visited = set()
    path = []
    cycles = []
    
    def dfs(node):
        if node in path:
            cycle_start = path.index(node)
            cycles.append(path[cycle_start:] + [node])
            return
        if node in visited:
            return
        
        visited.add(node)
        path.append(node)
        
        for dep in depends_on.get(node, []):
            # Strip JDK annotation prefix if present
            clean_dep = dep.split("] ")[-1] if "] " in dep else dep
            dfs(clean_dep)
        
        path.pop()
    
    for node in depends_on:
        path = []
        dfs(node)
    
    return cycles


def calculate_blast_radius(comp_name: str, depended_on_by: dict,
                            comp_by_name: dict, depth: int = 0) -> dict:
    """
    Calculate the blast radius (cascading impact) if comp_name fails during patching.
    """
    if depth > 10:  # Guard against infinite recursion
        return {"direct": [], "indirect": [], "total": 0}
    
    direct_consumers = depended_on_by.get(comp_name, [])
    indirect = []
    
    for consumer in direct_consumers:
        downstream = calculate_blast_radius(consumer, depended_on_by, comp_by_name, depth + 1)
        indirect.extend(downstream["direct"])
        indirect.extend(downstream["indirect"])
    
    return {
        "direct": direct_consumers,
        "indirect": list(set(indirect) - set(direct_consumers)),
        "total": len(direct_consumers) + len(set(indirect) - set(direct_consumers))
    }


def generate_patch_order(components: list[dict], depends_on: dict) -> list[str]:
    """
    Topological sort to determine safe patch execution order.
    Components with no dependencies go first.
    """
    # Build in-degree map
    in_degree = {c["name"]: 0 for c in components}
    for comp_name, deps in depends_on.items():
        for dep in deps:
            clean_dep = dep.split("] ")[-1] if "] " in dep else dep
            if clean_dep in in_degree:
                in_degree[comp_name] = in_degree.get(comp_name, 0) + 1
    
    # Kahn's algorithm for topological sort
    queue = deque([name for name, deg in in_degree.items() if deg == 0])
    ordered = []
    
    while queue:
        node = queue.popleft()
        ordered.append(node)
        
        # Reduce in-degree of dependents
        for other_comp, other_deps in depends_on.items():
            clean_deps = [d.split("] ")[-1] if "] " in d else d for d in other_deps]
            if node in clean_deps:
                in_degree[other_comp] -= 1
                if in_degree[other_comp] == 0:
                    queue.append(other_comp)
    
    # Add any remaining (circular dependency victims)
    remaining = [c["name"] for c in components if c["name"] not in ordered]
    ordered.extend(remaining)
    
    return ordered


def find_parallel_groups(components: list[dict], patch_order: list[str],
                         depends_on: dict) -> list[list[str]]:
    """
    Find groups of components that can be patched in parallel
    (no dependencies between members of the same group).
    """
    groups = []
    assigned = set()
    
    for comp_name in patch_order:
        if comp_name in assigned:
            continue
        
        group = [comp_name]
        assigned.add(comp_name)
        
        comp_deps = set(
            d.split("] ")[-1] if "] " in d else d
            for d in depends_on.get(comp_name, [])
        )
        
        for other_name in patch_order:
            if other_name in assigned:
                continue
            
            # Can be parallel if: no dependency between them
            other_deps = set(
                d.split("] ")[-1] if "] " in d else d
                for d in depends_on.get(other_name, [])
            )
            
            if (comp_name not in other_deps and
                other_name not in comp_deps and
                comp_name not in depends_on.get(other_name, []) and
                other_name not in depends_on.get(comp_name, [])):
                
                # Also check they're on different hosts
                comp = next((c for c in components if c["name"] == comp_name), None)
                other = next((c for c in components if c["name"] == other_name), None)
                
                if (comp and other and
                    comp.get("hostname") != other.get("hostname")):
                    group.append(other_name)
                    assigned.add(other_name)
        
        if group:
            groups.append(group)
    
    return groups


def main():
    parser = argparse.ArgumentParser(description="MAMP Middleware Dependency Mapper")
    parser.add_argument("--input", default="workspace/current_state.json",
                        help="Input: current_state.json from scan_middleware.py")
    parser.add_argument("--output", default="workspace/dependencies.json",
                        help="Output: dependencies.json")
    
    args = parser.parse_args()
    
    # Load current state
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[ERROR] Input file not found: {args.input}")
        print("[ERROR] Run scan_middleware.py first")
        sys.exit(1)
    
    with open(input_path, encoding="utf-8") as f:
        state = json.load(f)
    
    components = state.get("components", [])
    if not components:
        print("[ERROR] No components found in current_state.json")
        sys.exit(1)
    
    print(f"[MAMP] Building dependency map for {len(components)} components...")
    
    # Build dependency graph
    graph = build_dependency_graph(components)
    depends_on = graph["depends_on"]
    depended_on_by = graph["depended_on_by"]
    
    # Detect circular dependencies
    cycles = detect_circular_dependencies(depends_on)
    
    # Calculate blast radius for each component
    comp_by_name = {c["name"]: c for c in components}
    blast_radii = {}
    for comp in components:
        blast_radii[comp["name"]] = calculate_blast_radius(
            comp["name"], depended_on_by, comp_by_name
        )
    
    # Generate safe patch order
    patch_order = generate_patch_order(components, depends_on)
    
    # Find parallel execution groups
    parallel_groups = find_parallel_groups(components, patch_order, depends_on)
    
    # Find single points of failure
    spof = [
        name for name, blast in blast_radii.items()
        if blast["total"] >= 3 and
        not next((c for c in components
                  if c["name"] == name and c.get("is_clustered")), None)
    ]
    
    # Assemble output
    output = {
        "metadata": {
            "generated_at": __import__("datetime").datetime.now().isoformat(),
            "component_count": len(components),
            "relationship_count": sum(len(v) for v in depends_on.values()),
            "circular_dependencies_found": len(cycles),
            "single_points_of_failure": len(spof)
        },
        "depends_on": depends_on,
        "depended_on_by": depended_on_by,
        "blast_radius": blast_radii,
        "circular_dependencies": cycles,
        "single_points_of_failure": spof,
        "recommended_patch_order": patch_order,
        "parallel_execution_groups": parallel_groups
    }
    
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
    
    print(f"[MAMP] ✓ Dependency map complete")
    print(f"[MAMP] ✓ Relationships mapped: {sum(len(v) for v in depends_on.values())}")
    
    if cycles:
        print(f"[MAMP] ⚠ CIRCULAR DEPENDENCIES DETECTED: {len(cycles)}")
        for cycle in cycles:
            print(f"         → {' → '.join(cycle)}")
    else:
        print(f"[MAMP] ✓ No circular dependencies detected")
    
    if spof:
        print(f"[MAMP] ⚠ Single Points of Failure: {', '.join(spof)}")
    
    print(f"[MAMP] ✓ Safe patch order: {' → '.join(patch_order)}")
    print(f"\n=== DEPENDENCY SUMMARY ===")
    print(f"Total Relationships : {sum(len(v) for v in depends_on.values())}")
    print(f"Circular Deps       : {len(cycles)}")
    print(f"SPOFs               : {len(spof)}")
    print(f"Parallel Groups     : {len(parallel_groups)}")
    print(f"Output              : {output_path}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
