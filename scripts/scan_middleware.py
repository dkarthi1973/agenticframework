#!/usr/bin/env python3
"""
scan_middleware.py — Middleware State Scanner
MAMP: Multi-Agent Middleware Automation Platform

Reads middleware component inventory from multiple sources:
  - Ansible inventory files (YAML/INI)
  - ServiceNow CMDB (via REST API)
  - Local config file (demo/offline mode)

Outputs: JSON file with current state of all middleware components.

Usage:
  python scripts/scan_middleware.py --env PROD --output workspace/current_state.json
  python scripts/scan_middleware.py --env DEV --mode demo
  python scripts/scan_middleware.py --env SIT --source ansible --inventory path/to/inventory.yml

Author: Karthi | Banking IT & Middleware Automation
"""

import argparse
import json
import os
import sys
import datetime
import socket
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Optional


# ─── Data Models ──────────────────────────────────────────────────────────────

@dataclass
class CVEEntry:
    cve_id: str
    cvss_score: float
    severity: str       # CRITICAL | HIGH | MEDIUM | LOW
    description: str
    published_date: str
    exploit_available: bool = False
    patch_available: bool = True


@dataclass
class ComponentState:
    name: str
    component_type: str         # apache | tomcat | websphere | weblogic | documentum | abinitio | mq
    hostname: str
    environment: str
    current_version: str
    latest_version: str
    config_path: str
    last_patched: Optional[str]
    last_patch_cr: Optional[str]   # ServiceNow Change Request number
    connected_apps: list = field(default_factory=list)
    open_cves: list = field(default_factory=list)
    is_clustered: bool = False
    cluster_members: list = field(default_factory=list)
    is_payment_path: bool = False
    port: Optional[int] = None
    jdk_version: Optional[str] = None
    eol: bool = False
    backup_available: bool = False
    backup_path: Optional[str] = None
    appdynamics_agent: Optional[str] = None
    servicenow_ci_id: Optional[str] = None


# ─── Demo Data Generator ───────────────────────────────────────────────────────

DEMO_COMPONENTS = {
    "DEV": [
        {
            "name": "apache-dev-01",
            "component_type": "apache",
            "hostname": "appdev01.bank.local",
            "current_version": "2.4.51",
            "latest_version": "2.4.62",
            "config_path": "/etc/httpd/conf",
            "last_patched": "2024-03-10",
            "last_patch_cr": None,
            "connected_apps": ["app-portal", "api-gateway"],
            "port": 80,
            "jdk_version": None,
            "is_clustered": False,
            "is_payment_path": False,
            "backup_available": True,
            "backup_path": "/backup/apache-dev-01/2024-03-10",
            "appdynamics_agent": "24.1.0",
            "open_cves": [
                {"cve_id": "CVE-2023-25690", "cvss_score": 9.8, "severity": "CRITICAL",
                 "description": "HTTP Request Smuggling vulnerability", "published_date": "2023-03-07",
                 "exploit_available": True, "patch_available": True},
                {"cve_id": "CVE-2023-27522", "cvss_score": 7.5, "severity": "HIGH",
                 "description": "HTTP Response Splitting vulnerability", "published_date": "2023-03-07",
                 "exploit_available": False, "patch_available": True},
            ]
        },
        {
            "name": "tomcat-dev-01",
            "component_type": "tomcat",
            "hostname": "appdev01.bank.local",
            "current_version": "9.0.65",
            "latest_version": "9.0.93",
            "config_path": "/opt/tomcat/conf",
            "last_patched": "2024-01-15",
            "last_patch_cr": None,
            "connected_apps": ["core-banking-app", "mobile-backend"],
            "port": 8080,
            "jdk_version": "11.0.19",
            "is_clustered": True,
            "cluster_members": ["tomcat-dev-01", "tomcat-dev-02"],
            "is_payment_path": False,
            "backup_available": True,
            "backup_path": "/backup/tomcat-dev-01/2024-01-15",
            "appdynamics_agent": "24.1.0",
            "open_cves": [
                {"cve_id": "CVE-2023-28709", "cvss_score": 7.5, "severity": "HIGH",
                 "description": "Denial of Service vulnerability", "published_date": "2023-05-22",
                 "exploit_available": False, "patch_available": True},
            ]
        },
        {
            "name": "tomcat-dev-02",
            "component_type": "tomcat",
            "hostname": "appdev02.bank.local",
            "current_version": "9.0.65",
            "latest_version": "9.0.93",
            "config_path": "/opt/tomcat/conf",
            "last_patched": "2024-01-15",
            "last_patch_cr": None,
            "connected_apps": ["core-banking-app", "mobile-backend"],
            "port": 8080,
            "jdk_version": "11.0.19",
            "is_clustered": True,
            "cluster_members": ["tomcat-dev-01", "tomcat-dev-02"],
            "is_payment_path": False,
            "backup_available": True,
            "backup_path": "/backup/tomcat-dev-02/2024-01-15",
            "appdynamics_agent": "24.1.0",
            "open_cves": [
                {"cve_id": "CVE-2023-28709", "cvss_score": 7.5, "severity": "HIGH",
                 "description": "Denial of Service vulnerability", "published_date": "2023-05-22",
                 "exploit_available": False, "patch_available": True},
            ]
        },
    ],
    "SIT": [
        {
            "name": "apache-sit-01",
            "component_type": "apache",
            "hostname": "appsit01.bank.local",
            "current_version": "2.4.54",
            "latest_version": "2.4.62",
            "config_path": "/etc/httpd/conf",
            "last_patched": "2024-06-20",
            "last_patch_cr": "CR-2024-0890",
            "connected_apps": ["app-portal", "api-gateway", "ibm-mq-bridge"],
            "port": 443,
            "jdk_version": None,
            "is_clustered": False,
            "is_payment_path": True,
            "backup_available": True,
            "backup_path": "/backup/apache-sit-01/2024-06-20",
            "appdynamics_agent": "23.11.0",
            "open_cves": [
                {"cve_id": "CVE-2024-27316", "cvss_score": 7.5, "severity": "HIGH",
                 "description": "HTTP/2 CONTINUATION Flood vulnerability", "published_date": "2024-04-03",
                 "exploit_available": True, "patch_available": True},
            ]
        },
        {
            "name": "websphere-sit-01",
            "component_type": "websphere",
            "hostname": "appsit02.bank.local",
            "current_version": "9.0.5.14",
            "latest_version": "9.0.5.23",
            "config_path": "/opt/IBM/WebSphere/AppServer/profiles",
            "last_patched": "2023-11-10",
            "last_patch_cr": "CR-2023-2145",
            "connected_apps": ["core-banking", "trade-finance", "loan-management"],
            "port": 9443,
            "jdk_version": "8.0.8.20",
            "is_clustered": True,
            "cluster_members": ["websphere-sit-01", "websphere-sit-02"],
            "is_payment_path": True,
            "backup_available": True,
            "backup_path": "/backup/websphere-sit-01/2023-11-10",
            "appdynamics_agent": "23.8.0",
            "open_cves": [
                {"cve_id": "CVE-2023-50312", "cvss_score": 8.1, "severity": "HIGH",
                 "description": "Information disclosure vulnerability", "published_date": "2024-02-05",
                 "exploit_available": False, "patch_available": True},
                {"cve_id": "CVE-2024-25026", "cvss_score": 7.5, "severity": "HIGH",
                 "description": "Denial of Service vulnerability", "published_date": "2024-03-28",
                 "exploit_available": False, "patch_available": True},
            ]
        },
    ],
    "UAT": [
        {
            "name": "apache-uat-01",
            "component_type": "apache",
            "hostname": "appuat01.bank.local",
            "current_version": "2.4.58",
            "latest_version": "2.4.62",
            "config_path": "/etc/httpd/conf",
            "last_patched": "2024-09-15",
            "last_patch_cr": "CR-2024-1820",
            "connected_apps": ["app-portal"],
            "port": 443,
            "is_clustered": False,
            "is_payment_path": False,
            "backup_available": True,
            "backup_path": "/backup/apache-uat-01/2024-09-15",
            "appdynamics_agent": "24.3.0",
            "jdk_version": None,
            "open_cves": []
        },
        {
            "name": "weblogic-uat-01",
            "component_type": "weblogic",
            "hostname": "appuat02.bank.local",
            "current_version": "14.1.1.0.0",
            "latest_version": "14.1.2.0.0",
            "config_path": "/opt/oracle/middleware/user_projects/domains",
            "last_patched": "2024-04-10",
            "last_patch_cr": "CR-2024-0650",
            "connected_apps": ["trade-finance", "fx-system", "payment-gateway"],
            "port": 7001,
            "jdk_version": "17.0.9",
            "is_clustered": True,
            "cluster_members": ["weblogic-uat-01", "weblogic-uat-02"],
            "is_payment_path": True,
            "backup_available": True,
            "backup_path": "/backup/weblogic-uat-01/2024-04-10",
            "appdynamics_agent": "23.11.0",
            "open_cves": [
                {"cve_id": "CVE-2024-20994", "cvss_score": 6.5, "severity": "MEDIUM",
                 "description": "Unauthorized data access vulnerability", "published_date": "2024-01-16",
                 "exploit_available": False, "patch_available": True},
                {"cve_id": "CVE-2024-21006", "cvss_score": 7.4, "severity": "HIGH",
                 "description": "Remote code execution vulnerability", "published_date": "2024-04-16",
                 "exploit_available": False, "patch_available": True},
            ]
        },
        {
            "name": "documentum-uat-01",
            "component_type": "documentum",
            "hostname": "appuat03.bank.local",
            "current_version": "16.4.0.055",
            "latest_version": "16.7.0.000",
            "config_path": "/opt/dctm/product",
            "last_patched": "2023-08-20",
            "last_patch_cr": "CR-2023-1650",
            "connected_apps": ["document-management", "kyc-system", "loan-docs"],
            "port": 1489,
            "jdk_version": "11.0.20",
            "is_clustered": False,
            "is_payment_path": False,
            "backup_available": True,
            "backup_path": "/backup/documentum-uat-01/2023-08-20",
            "appdynamics_agent": None,
            "open_cves": [
                {"cve_id": "CVE-2023-44313", "cvss_score": 9.1, "severity": "CRITICAL",
                 "description": "Server-Side Request Forgery vulnerability", "published_date": "2023-11-14",
                 "exploit_available": True, "patch_available": True},
            ]
        },
    ],
    "PROD": [
        {
            "name": "apache-prod-01",
            "component_type": "apache",
            "hostname": "appprod01.bank.local",
            "current_version": "2.4.58",
            "latest_version": "2.4.62",
            "config_path": "/etc/httpd/conf",
            "last_patched": "2024-10-05",
            "last_patch_cr": "CR-2024-2850",
            "connected_apps": ["internet-banking", "mobile-api", "payment-gateway"],
            "port": 443,
            "is_clustered": True,
            "cluster_members": ["apache-prod-01", "apache-prod-02"],
            "is_payment_path": True,
            "backup_available": True,
            "backup_path": "/backup/apache-prod-01/2024-10-05",
            "appdynamics_agent": "24.4.0",
            "jdk_version": None,
            "open_cves": [
                {"cve_id": "CVE-2024-38476", "cvss_score": 9.1, "severity": "CRITICAL",
                 "description": "Information disclosure vulnerability in mod_rewrite", "published_date": "2024-07-01",
                 "exploit_available": True, "patch_available": True},
            ]
        },
        {
            "name": "websphere-prod-01",
            "component_type": "websphere",
            "hostname": "appprod02.bank.local",
            "current_version": "9.0.5.18",
            "latest_version": "9.0.5.23",
            "config_path": "/opt/IBM/WebSphere/AppServer/profiles",
            "last_patched": "2024-06-15",
            "last_patch_cr": "CR-2024-1450",
            "connected_apps": ["core-banking", "neft-rtgs", "trade-finance"],
            "port": 9443,
            "jdk_version": "8.0.8.25",
            "is_clustered": True,
            "cluster_members": ["websphere-prod-01", "websphere-prod-02", "websphere-prod-03"],
            "is_payment_path": True,
            "backup_available": True,
            "backup_path": "/backup/websphere-prod-01/2024-06-15",
            "appdynamics_agent": "24.2.0",
            "open_cves": [
                {"cve_id": "CVE-2024-25026", "cvss_score": 7.5, "severity": "HIGH",
                 "description": "Denial of Service vulnerability", "published_date": "2024-03-28",
                 "exploit_available": False, "patch_available": True},
            ]
        },
        {
            "name": "weblogic-prod-01",
            "component_type": "weblogic",
            "hostname": "appprod04.bank.local",
            "current_version": "14.1.1.0.0",
            "latest_version": "14.1.2.0.0",
            "config_path": "/opt/oracle/middleware/user_projects/domains",
            "last_patched": "2024-07-20",
            "last_patch_cr": "CR-2024-1890",
            "connected_apps": ["payment-gateway", "forex-trading", "swift-messaging"],
            "port": 7001,
            "jdk_version": "17.0.11",
            "is_clustered": True,
            "cluster_members": ["weblogic-prod-01", "weblogic-prod-02"],
            "is_payment_path": True,
            "backup_available": True,
            "backup_path": "/backup/weblogic-prod-01/2024-07-20",
            "appdynamics_agent": "24.3.0",
            "open_cves": [
                {"cve_id": "CVE-2024-21006", "cvss_score": 7.4, "severity": "HIGH",
                 "description": "Remote code execution vulnerability", "published_date": "2024-04-16",
                 "exploit_available": False, "patch_available": True},
            ]
        },
        {
            "name": "documentum-prod-01",
            "component_type": "documentum",
            "hostname": "appprod05.bank.local",
            "current_version": "16.4.0.055",
            "latest_version": "16.7.0.000",
            "config_path": "/opt/dctm/product",
            "last_patched": "2023-10-15",
            "last_patch_cr": "CR-2023-2890",
            "connected_apps": ["document-vault", "kyc-system", "regulatory-reporting"],
            "port": 1489,
            "jdk_version": "11.0.20",
            "is_clustered": False,
            "is_payment_path": False,
            "backup_available": True,
            "backup_path": "/backup/documentum-prod-01/2023-10-15",
            "appdynamics_agent": None,
            "open_cves": [
                {"cve_id": "CVE-2023-44313", "cvss_score": 9.1, "severity": "CRITICAL",
                 "description": "Server-Side Request Forgery vulnerability", "published_date": "2023-11-14",
                 "exploit_available": True, "patch_available": True},
            ]
        },
    ]
}


# ─── Source Adapters ───────────────────────────────────────────────────────────

def load_from_demo(env: str) -> list[dict]:
    """Returns realistic demo data for the given environment."""
    env_upper = env.upper()
    if env_upper not in DEMO_COMPONENTS:
        print(f"[WARN] Unknown environment '{env}'. Using DEV demo data.")
        env_upper = "DEV"
    
    components = []
    for c in DEMO_COMPONENTS[env_upper]:
        comp = dict(c)
        comp["environment"] = env_upper
        comp.setdefault("eol", False)
        comp.setdefault("servicenow_ci_id", f"CI{hash(comp['name']) % 100000:06d}")
        components.append(comp)
    
    return components


def load_from_ansible(inventory_path: str, env: str) -> list[dict]:
    """
    Reads Ansible inventory YAML and extracts middleware component data.
    Supports both YAML and INI inventory formats.
    """
    try:
        import yaml
        with open(inventory_path) as f:
            inventory = yaml.safe_load(f)
        
        components = []
        # Navigate Ansible inventory structure: all > children > middleware_hosts
        hosts = inventory.get("all", {}).get("children", {}).get("middleware_hosts", {}).get("hosts", {})
        
        for hostname, host_vars in hosts.items():
            if host_vars.get("env", "").upper() != env.upper():
                continue
            
            comp = {
                "name": host_vars.get("component_name", hostname),
                "component_type": host_vars.get("middleware_type", "unknown"),
                "hostname": hostname,
                "environment": env.upper(),
                "current_version": host_vars.get("installed_version", "unknown"),
                "latest_version": host_vars.get("latest_version", "unknown"),
                "config_path": host_vars.get("config_path", "/etc"),
                "last_patched": host_vars.get("last_patched"),
                "last_patch_cr": host_vars.get("last_cr"),
                "connected_apps": host_vars.get("connected_apps", []),
                "open_cves": host_vars.get("open_cves", []),
                "is_clustered": host_vars.get("clustered", False),
                "is_payment_path": host_vars.get("payment_path", False),
                "port": host_vars.get("service_port"),
                "jdk_version": host_vars.get("jdk_version"),
                "backup_available": host_vars.get("backup_available", False),
                "backup_path": host_vars.get("backup_path"),
                "appdynamics_agent": host_vars.get("appd_agent_version"),
            }
            components.append(comp)
        
        return components
    
    except ImportError:
        print("[ERROR] PyYAML not installed. Run: pip install pyyaml")
        sys.exit(1)
    except FileNotFoundError:
        print(f"[ERROR] Ansible inventory not found: {inventory_path}")
        sys.exit(1)


def load_from_servicenow(instance_url: str, username: str, password: str, env: str) -> list[dict]:
    """
    Fetches middleware CIs from ServiceNow CMDB via REST API.
    Requires: pip install requests
    """
    try:
        import requests
        from requests.auth import HTTPBasicAuth
        
        auth = HTTPBasicAuth(username, password)
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        
        # Query CMDB for middleware components
        query = f"install_status=1^u_environment={env.upper()}^category=Middleware"
        url = f"{instance_url}/api/now/table/cmdb_ci_middleware"
        
        response = requests.get(url, auth=auth, headers=headers,
                                params={"sysparm_query": query, "sysparm_limit": 200})
        response.raise_for_status()
        
        components = []
        for ci in response.json().get("result", []):
            comp = {
                "name": ci.get("name", ""),
                "component_type": _detect_type_from_ci(ci.get("short_description", "")),
                "hostname": ci.get("u_hostname", ""),
                "environment": env.upper(),
                "current_version": ci.get("version", "unknown"),
                "latest_version": "check-vendor",
                "config_path": ci.get("u_config_path", ""),
                "last_patched": ci.get("u_last_patched"),
                "last_patch_cr": ci.get("u_last_change_request"),
                "connected_apps": [],
                "open_cves": [],
                "servicenow_ci_id": ci.get("sys_id"),
            }
            components.append(comp)
        
        return components
    
    except ImportError:
        print("[ERROR] requests not installed. Run: pip install requests")
        sys.exit(1)


def _detect_type_from_ci(description: str) -> str:
    """Detect middleware type from ServiceNow CI description."""
    desc_lower = description.lower()
    if "apache" in desc_lower:
        return "apache"
    elif "tomcat" in desc_lower:
        return "tomcat"
    elif "websphere" in desc_lower:
        return "websphere"
    elif "weblogic" in desc_lower:
        return "weblogic"
    elif "documentum" in desc_lower:
        return "documentum"
    elif "ab initio" in desc_lower or "abinitio" in desc_lower:
        return "abinitio"
    elif "mq" in desc_lower or "message" in desc_lower:
        return "mq"
    return "unknown"


# ─── Main ──────────────────────────────────────────────────────────────────────

def scan_environment(env: str, mode: str = "demo",
                     inventory_path: Optional[str] = None,
                     sn_url: Optional[str] = None,
                     sn_user: Optional[str] = None,
                     sn_pass: Optional[str] = None) -> list[dict]:
    """
    Main scan function. Returns list of component state dicts.
    Works from CLI (subprocess by Claude Code) or imported as module.
    """
    if mode == "demo":
        return load_from_demo(env)
    elif mode == "ansible" and inventory_path:
        return load_from_ansible(inventory_path, env)
    elif mode == "servicenow" and sn_url:
        return load_from_servicenow(sn_url, sn_user, sn_pass, env)
    else:
        print(f"[WARN] Mode '{mode}' not fully configured. Falling back to demo data.")
        return load_from_demo(env)


def main():
    parser = argparse.ArgumentParser(description="MAMP Middleware State Scanner")
    parser.add_argument("--env", required=True, choices=["DEV", "SIT", "UAT", "PROD"],
                        help="Target environment")
    parser.add_argument("--mode", default="demo",
                        choices=["demo", "ansible", "servicenow"],
                        help="Data source mode (default: demo)")
    parser.add_argument("--output", default="workspace/current_state.json",
                        help="Output JSON file path")
    parser.add_argument("--inventory", help="Path to Ansible inventory file (ansible mode)")
    parser.add_argument("--sn-url", help="ServiceNow instance URL (servicenow mode)")
    parser.add_argument("--sn-user", help="ServiceNow username")
    parser.add_argument("--sn-pass", help="ServiceNow password")
    
    args = parser.parse_args()
    
    print(f"[MAMP] Scanning middleware components — Environment: {args.env}")
    print(f"[MAMP] Mode: {args.mode}")
    
    components = scan_environment(
        env=args.env,
        mode=args.mode,
        inventory_path=args.inventory,
        sn_url=args.sn_url,
        sn_user=args.sn_user,
        sn_pass=args.sn_pass
    )
    
    # Add scan metadata
    output = {
        "scan_metadata": {
            "timestamp": datetime.datetime.now().isoformat(),
            "environment": args.env,
            "mode": args.mode,
            "scanned_by": os.getenv("USERNAME") or os.getenv("USER") or "unknown",
            "hostname": socket.gethostname(),
            "component_count": len(components)
        },
        "components": components
    }
    
    # Write output
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"[MAMP] ✓ Scan complete — {len(components)} components found")
    print(f"[MAMP] ✓ Output written to: {output_path}")
    
    # Summary to stdout for agent consumption
    print(f"\n=== SCAN SUMMARY ===")
    print(f"Environment : {args.env}")
    print(f"Components  : {len(components)}")
    
    type_counts = {}
    for c in components:
        ct = c.get("component_type", "unknown")
        type_counts[ct] = type_counts.get(ct, 0) + 1
    
    for comp_type, count in sorted(type_counts.items()):
        print(f"  {comp_type:<15} : {count}")
    
    total_cves = sum(len(c.get("open_cves", [])) for c in components)
    critical_cves = sum(
        1 for c in components
        for cve in c.get("open_cves", [])
        if cve.get("severity") == "CRITICAL"
    )
    print(f"\nOpen CVEs   : {total_cves} (Critical: {critical_cves})")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
