"""
SQLite database models for the Proactive Middleware Self-Healing Platform.
"""

import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any
import json

class Database:
    """SQLite database manager for the platform."""
    
    def __init__(self, db_path: str = "middleware_platform.db"):
        self.db_path = db_path
        self.init_db()
    
    def get_connection(self):
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        """Initialize database tables."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Middleware Instances Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS middleware_instances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                type TEXT NOT NULL,
                host TEXT NOT NULL,
                port INTEGER NOT NULL,
                status TEXT DEFAULT 'healthy',
                last_health_check TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Health Metrics Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS health_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                middleware_id INTEGER NOT NULL,
                cpu_usage REAL,
                memory_usage REAL,
                disk_usage REAL,
                request_count INTEGER,
                error_count INTEGER,
                response_time_ms REAL,
                ssl_cert_expiry_days INTEGER,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (middleware_id) REFERENCES middleware_instances(id)
            )
        ''')
        
        # Predictions Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                middleware_id INTEGER NOT NULL,
                issue_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                confidence_score REAL,
                predicted_time_hours INTEGER,
                description TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP,
                FOREIGN KEY (middleware_id) REFERENCES middleware_instances(id)
            )
        ''')
        
        # Remediation Actions Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS remediation_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prediction_id INTEGER NOT NULL,
                action_type TEXT NOT NULL,
                playbook_name TEXT,
                parameters TEXT,
                status TEXT DEFAULT 'pending',
                result TEXT,
                executed_at TIMESTAMP,
                completed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (prediction_id) REFERENCES predictions(id)
            )
        ''')
        
        # ServiceNow Incidents Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS servicenow_incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE,
                middleware_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                severity TEXT,
                status TEXT DEFAULT 'open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP,
                resolution_notes TEXT,
                FOREIGN KEY (middleware_id) REFERENCES middleware_instances(id)
            )
        ''')
        
        # Configuration Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS configurations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                middleware_id INTEGER NOT NULL,
                config_key TEXT NOT NULL,
                config_value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (middleware_id) REFERENCES middleware_instances(id)
            )
        ''')
        
        # Agent Logs Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS agent_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT NOT NULL,
                action TEXT NOT NULL,
                status TEXT,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_middleware_instance(self, name: str, mtype: str, host: str, port: int) -> int:
        """Add a new middleware instance."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO middleware_instances (name, type, host, port)
            VALUES (?, ?, ?, ?)
        ''', (name, mtype, host, port))
        conn.commit()
        instance_id = cursor.lastrowid
        conn.close()
        return instance_id
    
    def get_all_middleware_instances(self) -> List[Dict[str, Any]]:
        """Get all middleware instances."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM middleware_instances')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_middleware_instance(self, instance_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific middleware instance."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM middleware_instances WHERE id = ?', (instance_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def update_middleware_status(self, instance_id: int, status: str):
        """Update middleware instance status."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE middleware_instances 
            SET status = ?, last_health_check = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (status, instance_id))
        conn.commit()
        conn.close()
    
    def add_health_metric(self, middleware_id: int, **kwargs) -> int:
        """Add a health metric record."""
        conn = self.get_connection()
        cursor = conn.cursor()
        columns = ['middleware_id'] + list(kwargs.keys())
        placeholders = ','.join(['?' for _ in columns])
        values = [middleware_id] + list(kwargs.values())
        
        cursor.execute(f'''
            INSERT INTO health_metrics ({','.join(columns)})
            VALUES ({placeholders})
        ''', values)
        conn.commit()
        metric_id = cursor.lastrowid
        conn.close()
        return metric_id
    
    def get_latest_health_metrics(self, middleware_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """Get latest health metrics for a middleware instance."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM health_metrics 
            WHERE middleware_id = ?
            ORDER BY recorded_at DESC
            LIMIT ?
        ''', (middleware_id, limit))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def add_prediction(self, middleware_id: int, issue_type: str, severity: str, 
                      confidence_score: float, predicted_time_hours: int, description: str) -> int:
        """Add a prediction record."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO predictions (middleware_id, issue_type, severity, confidence_score, 
                                     predicted_time_hours, description)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (middleware_id, issue_type, severity, confidence_score, predicted_time_hours, description))
        conn.commit()
        prediction_id = cursor.lastrowid
        conn.close()
        return prediction_id
    
    def get_pending_predictions(self) -> List[Dict[str, Any]]:
        """Get all pending predictions."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT p.*, m.name as middleware_name, m.type as middleware_type
            FROM predictions p
            JOIN middleware_instances m ON p.middleware_id = m.id
            WHERE p.status = 'pending'
            ORDER BY p.created_at DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def update_prediction_status(self, prediction_id: int, status: str):
        """Update prediction status."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE predictions 
            SET status = ?, resolved_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (status, prediction_id))
        conn.commit()
        conn.close()
    
    def add_remediation_action(self, prediction_id: int, action_type: str, 
                              playbook_name: str, parameters: Dict[str, Any]) -> int:
        """Add a remediation action."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO remediation_actions (prediction_id, action_type, playbook_name, parameters)
            VALUES (?, ?, ?, ?)
        ''', (prediction_id, action_type, playbook_name, json.dumps(parameters)))
        conn.commit()
        action_id = cursor.lastrowid
        conn.close()
        return action_id
    
    def get_pending_remediation_actions(self) -> List[Dict[str, Any]]:
        """Get all pending remediation actions."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT ra.*, p.issue_type, m.name as middleware_name
            FROM remediation_actions ra
            JOIN predictions p ON ra.prediction_id = p.id
            JOIN middleware_instances m ON p.middleware_id = m.id
            WHERE ra.status = 'pending'
            ORDER BY ra.created_at ASC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def update_remediation_action(self, action_id: int, status: str, result: str = None):
        """Update remediation action status."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE remediation_actions 
            SET status = ?, result = ?, executed_at = CURRENT_TIMESTAMP, completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (status, result, action_id))
        conn.commit()
        conn.close()
    
    def create_servicenow_incident(self, middleware_id: int, title: str, 
                                  description: str, severity: str) -> str:
        """Create a ServiceNow incident."""
        conn = self.get_connection()
        cursor = conn.cursor()
        ticket_id = f"INC-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        cursor.execute('''
            INSERT INTO servicenow_incidents (ticket_id, middleware_id, title, description, severity)
            VALUES (?, ?, ?, ?, ?)
        ''', (ticket_id, middleware_id, title, description, severity))
        conn.commit()
        conn.close()
        return ticket_id
    
    def get_all_servicenow_incidents(self) -> List[Dict[str, Any]]:
        """Get all ServiceNow incidents."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT si.*, m.name as middleware_name
            FROM servicenow_incidents si
            JOIN middleware_instances m ON si.middleware_id = m.id
            ORDER BY si.created_at DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def resolve_servicenow_incident(self, ticket_id: str, resolution_notes: str):
        """Resolve a ServiceNow incident."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE servicenow_incidents 
            SET status = 'resolved', resolved_at = CURRENT_TIMESTAMP, resolution_notes = ?
            WHERE ticket_id = ?
        ''', (resolution_notes, ticket_id))
        conn.commit()
        conn.close()
    
    def add_agent_log(self, agent_name: str, action: str, status: str, details: str = None):
        """Add an agent log entry."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO agent_logs (agent_name, action, status, details)
            VALUES (?, ?, ?, ?)
        ''', (agent_name, action, status, details))
        conn.commit()
        conn.close()
    
    def get_agent_logs(self, agent_name: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get agent logs."""
        conn = self.get_connection()
        cursor = conn.cursor()
        if agent_name:
            cursor.execute('''
                SELECT * FROM agent_logs 
                WHERE agent_name = ?
                ORDER BY created_at DESC
                LIMIT ?
            ''', (agent_name, limit))
        else:
            cursor.execute('''
                SELECT * FROM agent_logs 
                ORDER BY created_at DESC
                LIMIT ?
            ''', (limit,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
