"""
Script to generate mock data for the Proactive Middleware Self-Healing Platform.
This populates the database with historical data for testing and demonstration.
"""

import os
import sys
import random
from datetime import datetime, timedelta
import json

# Add backend to path so we can import models
sys.path.insert(0, os.path.dirname(__file__))

from backend.models import Database
from backend.config import Config

def generate_mock_data():
    """Generate mock data for the platform."""
    print("Generating mock data...")
    
    # Ensure data directory exists
    os.makedirs("data", exist_ok=True)
    
    # Initialize database
    db = Database(Config.DATABASE_PATH)
    
    # 1. Add Middleware Instances
    print("Adding middleware instances...")
    instances = []
    for instance in Config.DEFAULT_MIDDLEWARE_INSTANCES:
        try:
            instance_id = db.add_middleware_instance(
                instance["name"],
                instance["type"],
                instance["host"],
                instance["port"]
            )
            instances.append({"id": instance_id, **instance})
        except Exception as e:
            print(f"Instance {instance['name']} might already exist: {e}")
            # Get existing instances
            existing = db.get_all_middleware_instances()
            instances = existing
    
    if not instances:
        instances = db.get_all_middleware_instances()
    
    # 2. Generate Historical Health Metrics (Last 7 days)
    print("Generating historical health metrics...")
    now = datetime.now()
    
    for instance in instances:
        # Generate 100 data points over the last 7 days
        for i in range(100):
            timestamp = now - timedelta(days=7) + timedelta(hours=i * 1.68)
            
            # Base metrics
            cpu = random.uniform(20, 60)
            mem = random.uniform(30, 70)
            disk = random.uniform(40, 80)
            
            # Add some spikes
            if random.random() < 0.1:
                cpu = random.uniform(80, 99)
            if random.random() < 0.1:
                mem = random.uniform(85, 95)
                
            # Create metric directly in DB with specific timestamp
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO health_metrics 
                (middleware_id, cpu_usage, memory_usage, disk_usage, request_count, 
                 error_count, response_time_ms, ssl_cert_expiry_days, recorded_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                instance["id"],
                round(cpu, 2),
                round(mem, 2),
                round(disk, 2),
                random.randint(1000, 5000),
                random.randint(0, 50),
                round(random.uniform(50, 200), 2),
                random.randint(10, 300),
                timestamp.isoformat()
            ))
            conn.commit()
            conn.close()
    
    # 3. Generate Predictions
    print("Generating predictions...")
    issue_types = list(Config.ISSUE_TYPES.keys())
    
    for _ in range(15):
        instance = random.choice(instances)
        issue_type = random.choice(issue_types)
        severity = random.choice(["warning", "critical"])
        
        # Create prediction
        pred_id = db.add_prediction(
            instance["id"],
            issue_type,
            severity,
            round(random.uniform(0.7, 0.99), 2),
            random.randint(12, 72),
            Config.ISSUE_TYPES[issue_type]["description"]
        )
        
        # 4. Generate Remediation Actions for some predictions
        if random.random() < 0.8:  # 80% of predictions have actions
            action_type = Config.ISSUE_TYPES[issue_type]["remediation"]
            playbook = Config.REMEDIATION_PLAYBOOKS.get(action_type, "default.yml")
            
            db.add_remediation_action(
                pred_id,
                action_type,
                playbook,
                {"middleware_name": instance["name"]}
            )
            
            # Update prediction status
            db.update_prediction_status(pred_id, "remediation_scheduled")
    
    # 5. Generate ServiceNow Incidents
    print("Generating ServiceNow incidents...")
    for i in range(10):
        instance = random.choice(instances)
        issue_type = random.choice(issue_types)
        severity = random.choice(["medium", "high", "critical"])
        
        try:
            ticket_id = db.create_servicenow_incident(
                instance["id"],
                f"[AI Predicted] {issue_type.replace('_', ' ').title()}",
                f"Automated incident created for {instance['name']}",
                severity
            )
            
            # Resolve some incidents
            if random.random() < 0.5:
                db.resolve_servicenow_incident(
                    ticket_id,
                    "Automatically resolved by AI remediation agent"
                )
        except Exception as e:
            # Skip if ticket already exists
            continue
    
    # 6. Generate Agent Logs
    print("Generating agent logs...")
    agents = ["monitoring_agent", "prediction_agent", "remediation_agent", "servicenow_agent"]
    actions = ["health_check", "analyze_metrics", "execute_playbook", "create_incident"]
    
    for _ in range(50):
        agent = random.choice(agents)
        action = random.choice(actions)
        status = "success" if random.random() < 0.9 else "error"
        
        db.add_agent_log(
            agent,
            action,
            status,
            f"Executed {action} with status {status}"
        )
    
    print("✓ Mock data generation complete!")

if __name__ == "__main__":
    generate_mock_data()
