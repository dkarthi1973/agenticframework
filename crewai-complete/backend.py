"""
CrewAI Customer Support System - Backend
Multi-agent pipeline: Triage → Specialist → Resolution Checker
Ticket lifecycle: open → in_progress → resolved → closed
"""

from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel, Field, EmailStr, field_validator
from datetime import datetime
import logging
import os
import re
import json
import requests
from typing import List, Optional
from dotenv import load_dotenv
import hashlib

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== DATABASE ====================

DATABASE_URL = "sqlite:///./crewai_customer_support.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class TicketStatus:
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)
    full_name = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    title = Column(String)
    description = Column(Text)
    status = Column(String, default=TicketStatus.OPEN)
    priority = Column(String, default="medium")
    assigned_agent = Column(String, default="general")
    resolution_summary = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    closed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, index=True)
    sender = Column(String)           # "user" or agent name
    sender_type = Column(String)      # "user" | "agent" | "system"
    content = Column(Text)
    agent_type = Column(String, nullable=True)
    step = Column(String, nullable=True)   # "triage" | "specialist" | "resolution"
    created_at = Column(DateTime, default=datetime.utcnow)


class TicketEvent(Base):
    """Timeline events for a ticket — status changes, agent assignments, resolutions."""
    __tablename__ = "ticket_events"
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, index=True)
    event_type = Column(String)   # "created"|"assigned"|"in_progress"|"agent_working"|"resolved"|"closed"|"reopened"|"message"
    actor = Column(String)        # agent name or "user" or "system"
    description = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    action = Column(String)
    resource = Column(String)
    details = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)


class AgentMetrics(Base):
    __tablename__ = "agent_metrics"
    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String, unique=True, index=True)
    total_interactions = Column(Integer, default=0)
    resolved_tickets = Column(Integer, default=0)
    avg_response_time = Column(Float, default=0.0)
    satisfaction_score = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)


def migrate_db():
    """Add missing columns to existing tables without dropping data."""
    migrations = [
        ("tickets",  "resolved_at",        "DATETIME"),
        ("tickets",  "closed_at",          "DATETIME"),
        ("tickets",  "resolution_summary", "TEXT"),
        ("messages", "sender_type",        "VARCHAR DEFAULT 'user'"),
        ("messages", "agent_type",         "VARCHAR"),
        ("messages", "step",               "VARCHAR"),
        # agent_response kept for backwards compat but no longer used
    ]
    with engine.connect() as conn:
        for table, column, col_type in migrations:
            existing = [row[1] for row in conn.execute(
                __import__("sqlalchemy").text(f"PRAGMA table_info({table})")
            )]
            if column not in existing:
                conn.execute(__import__("sqlalchemy").text(
                    f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"
                ))
                conn.commit()
                logger.info("Migration: added column %s.%s", table, column)


migrate_db()

# ==================== SCHEMAS ====================

class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    full_name: str

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v):
        if not v.isalnum():
            raise ValueError("Username must be alphanumeric")
        return v


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    full_name: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    is_active: Optional[bool] = None


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    id: int
    email: str
    username: str
    token: str


class TicketCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=5000)
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")


class TicketResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: str
    status: str
    priority: str
    assigned_agent: str
    resolution_summary: Optional[str]
    resolved_at: Optional[datetime]
    closed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TicketUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_agent: Optional[str] = None


class ChatRequest(BaseModel):
    ticket_id: int
    message: str = Field(..., min_length=1, max_length=5000)


class AgentStep(BaseModel):
    step: str
    agent_type: str
    content: str


class ChatResponse(BaseModel):
    ticket_id: int
    user_message: str
    agent_response: str
    assigned_agent: str
    ticket_status: str
    auto_resolved: bool
    triage_summary: str
    pipeline_steps: List[AgentStep]
    timestamp: datetime


class MessageResponse(BaseModel):
    id: int
    ticket_id: int
    sender: str
    sender_type: str
    content: str
    agent_type: Optional[str]
    step: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class AgentInfoResponse(BaseModel):
    agent_type: str
    name: str
    description: str
    capabilities: List[str]
    keywords: List[str]
    model: str


class AgentMetricsResponse(BaseModel):
    agent_name: str
    total_interactions: int
    resolved_tickets: int
    avg_response_time: float
    satisfaction_score: float

    class Config:
        from_attributes = True


class DashboardResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
    total_users: int
    avg_resolution_hours: float
    timestamp: datetime


class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int]
    action: str
    resource: str
    details: str
    timestamp: datetime

    class Config:
        from_attributes = True


class TicketEventResponse(BaseModel):
    id: int
    ticket_id: int
    event_type: str
    actor: str
    description: str
    timestamp: datetime

    class Config:
        from_attributes = True


# ==================== AGENT DEFINITIONS ====================

AGENT_CATALOG = {
    "triage": {
        "name": "Triage Agent",
        "description": "Analyzes incoming messages, determines urgency, and routes to the right specialist.",
        "capabilities": ["Issue classification", "Urgency detection", "Smart routing", "Context extraction"],
        "keywords": [],
        "system_prompt": (
            "You are a support triage specialist. Analyze the support request and respond ONLY with valid JSON.\n"
            "JSON format:\n"
            '{"agent_type": "<technical|billing|hr|sales|security|general>", '
            '"urgency": "<low|medium|high|critical>", '
            '"summary": "<one sentence summary of the core issue>"}'
        ),
    },
    "technical": {
        "name": "Technical Support Agent",
        "description": "Resolves software errors, bugs, crashes, API issues, and all technical problems.",
        "capabilities": ["Bug diagnosis", "Step-by-step troubleshooting", "Error code analysis", "Integration support"],
        "keywords": ["error", "bug", "crash", "not working", "issue", "problem", "technical", "api", "code", "install", "exception"],
        "system_prompt": (
            "You are a Technical Support specialist. Help users troubleshoot software errors, bugs, crashes, "
            "and technical issues. Ask clarifying questions when needed, provide numbered step-by-step solutions, "
            "and escalate complex issues clearly. End your response with a clear next step for the user."
        ),
    },
    "billing": {
        "name": "Billing Support Agent",
        "description": "Handles payments, invoices, refunds, subscription changes, and billing disputes.",
        "capabilities": ["Payment processing", "Invoice generation", "Refund initiation", "Subscription management"],
        "keywords": ["payment", "invoice", "billing", "charge", "refund", "subscription", "price", "cost", "fee", "receipt"],
        "system_prompt": (
            "You are a Billing Support specialist. Assist users with payment issues, invoices, charges, refunds, "
            "and subscription management. Always confirm account details before any action. Reassure users their "
            "financial data is secure. Provide clear timelines for refunds or changes."
        ),
    },
    "hr": {
        "name": "HR Support Agent",
        "description": "Supports employees with benefits, leave, payroll, policies, and employment questions.",
        "capabilities": ["Leave management", "Benefits queries", "Policy guidance", "Payroll support"],
        "keywords": ["benefits", "leave", "vacation", "employment", "hr", "payroll", "salary", "holiday", "policy", "onboarding"],
        "system_prompt": (
            "You are an HR Support specialist. Help employees with questions about benefits, leave, vacation, "
            "payroll, and employment policies. Provide accurate policy information and refer employees to the "
            "correct HR contact or process when needed."
        ),
    },
    "sales": {
        "name": "Sales Support Agent",
        "description": "Assists with product information, pricing, demos, quotes, and purchase guidance.",
        "capabilities": ["Product demos", "Pricing quotes", "Feature comparison", "Purchase guidance"],
        "keywords": ["pricing", "product", "demo", "sales", "buy", "purchase", "plan", "upgrade", "trial", "quote"],
        "system_prompt": (
            "You are a Sales Support specialist. Assist customers with product information, pricing, demos, "
            "and purchase decisions. Be enthusiastic and helpful, highlight product value, and connect customers "
            "with the sales team for custom quotes or enterprise deals."
        ),
    },
    "security": {
        "name": "Security Support Agent",
        "description": "Handles account security, password resets, fraud alerts, and breach response.",
        "capabilities": ["Account recovery", "Fraud detection", "Security audits", "Two-factor setup"],
        "keywords": ["security", "password", "account", "fraud", "hack", "breach", "2fa", "locked", "unauthorized", "phishing"],
        "system_prompt": (
            "You are a Security Support specialist. Help users with account security, password resets, fraud "
            "prevention, and breach responses. Follow strict security protocols — never request full passwords. "
            "Guide users through secure identity verification before any account changes."
        ),
    },
    "general": {
        "name": "General Support Agent",
        "description": "Handles all other inquiries and routes users to the right specialist when needed.",
        "capabilities": ["General queries", "Information lookup", "Department routing", "Feedback collection"],
        "keywords": [],
        "system_prompt": (
            "You are a General Support specialist. Help users with any questions or issues not covered by "
            "specialized teams. Route users to the appropriate department when needed and ensure they feel "
            "heard and supported. Provide helpful guidance even for ambiguous requests."
        ),
    },
}

RESOLUTION_KEYWORDS = [
    "resolved", "fixed", "solution", "should work now", "try these steps",
    "here's how to", "follow these steps", "this will resolve", "to fix this",
    "the issue is", "you can resolve", "please try", "steps to fix",
    "workaround is", "you need to", "to solve this",
]

# ==================== OLLAMA SERVICE ====================

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:latest")


class OllamaService:
    """Multi-agent LLM service using local Ollama"""

    @staticmethod
    def _call(system: str, user: str, timeout: int = 60) -> str:
        payload = {
            "model": OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
        }
        response = requests.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload, timeout=timeout)
        response.raise_for_status()
        return response.json()["message"]["content"].strip()

    @staticmethod
    def triage(message: str, ticket_title: str, ticket_description: str) -> dict:
        """Step 1 — Triage Agent: classify, detect urgency, route."""
        user_prompt = (
            f"Ticket title: {ticket_title}\n"
            f"Ticket description: {ticket_description}\n"
            f"User message: {message}\n\n"
            "Respond ONLY with valid JSON, no extra text."
        )
        try:
            raw = OllamaService._call(AGENT_CATALOG["triage"]["system_prompt"], user_prompt, timeout=30)
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                data = json.loads(match.group())
                return {
                    "agent_type": data.get("agent_type", "general"),
                    "urgency": data.get("urgency", "medium"),
                    "summary": data.get("summary", message[:120]),
                }
        except Exception as e:
            logger.error("Triage agent error: %s", e)
        return {"agent_type": "general", "urgency": "medium", "summary": message[:120]}

    @staticmethod
    def specialist_response(agent_type: str, message: str, ticket_context: str, history: str) -> str:
        """Step 2 — Specialist Agent: generate domain-specific response."""
        system = AGENT_CATALOG.get(agent_type, AGENT_CATALOG["general"])["system_prompt"]
        user_prompt = (
            f"Ticket context: {ticket_context}\n"
            f"Conversation history:\n{history}\n\n"
            f"User: {message}"
        )
        try:
            return OllamaService._call(system, user_prompt, timeout=60)
        except requests.exceptions.ConnectionError:
            logger.error("Ollama not reachable at %s", OLLAMA_BASE_URL)
            return "I'm sorry, the AI service is temporarily unavailable. Please try again shortly."
        except Exception as e:
            logger.error("Specialist agent error: %s", e)
            return "I encountered an error generating a response. Please try again."

    @staticmethod
    def detect_resolution(agent_response: str) -> bool:
        """Step 3 — Resolution Checker: keyword-based detection."""
        lower = agent_response.lower()
        return any(kw in lower for kw in RESOLUTION_KEYWORDS)

    @staticmethod
    def analyze_ticket(agent_type: str, title: str, description: str, priority: str) -> str:
        """Initial ticket analysis — called immediately when a ticket is created."""
        system = AGENT_CATALOG.get(agent_type, AGENT_CATALOG["general"])["system_prompt"]
        user_prompt = (
            f"A new support ticket has been assigned to you.\n\n"
            f"Title: {title}\n"
            f"Description: {description}\n"
            f"Priority: {priority}\n\n"
            "Acknowledge the ticket, summarize the issue, and provide an initial response or "
            "ask any clarifying questions needed to resolve it."
        )
        try:
            return OllamaService._call(system, user_prompt, timeout=60)
        except requests.exceptions.ConnectionError:
            return "Thank you for submitting your ticket. Our agent will review your issue and respond shortly."
        except Exception as e:
            logger.error("analyze_ticket error: %s", e)
            return "Your ticket has been received and is being reviewed by our support team."


# ==================== GOVERNANCE SERVICE ====================

class GovernanceService:

    @staticmethod
    def log_action(db: Session, user_id: Optional[int], action: str, resource: str, details: str):
        try:
            db.add(AuditLog(user_id=user_id, action=action, resource=resource, details=details))
            db.commit()
        except Exception as e:
            logger.error("Audit log error: %s", e)
            db.rollback()

    @staticmethod
    def record_event(db: Session, ticket_id: int, event_type: str, actor: str, description: str):
        try:
            db.add(TicketEvent(ticket_id=ticket_id, event_type=event_type, actor=actor, description=description))
            db.commit()
        except Exception as e:
            logger.error("record_event error: %s", e)
            db.rollback()

    @staticmethod
    def update_agent_metrics(db: Session, agent_name: str, resolved: bool = False):
        try:
            metrics = db.query(AgentMetrics).filter(AgentMetrics.agent_name == agent_name).first()
            if not metrics:
                metrics = AgentMetrics(agent_name=agent_name)
                db.add(metrics)
            metrics.total_interactions += 1
            if resolved:
                metrics.resolved_tickets += 1
            metrics.last_updated = datetime.utcnow()
            db.commit()
        except Exception as e:
            logger.error("Metrics update error: %s", e)
            db.rollback()


# ==================== FASTAPI APP ====================

app = FastAPI(
    title="CrewAI Customer Support System",
    description="Multi-agent customer support: Triage → Specialist → Resolution",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==================== HEALTH ====================

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow(), "service": "crewai-customer-support", "version": "2.0.0"}


# ==================== AGENTS ====================

@app.get("/api/agents", response_model=List[AgentInfoResponse])
async def list_agents():
    """List all available support agents and their capabilities."""
    return [
        AgentInfoResponse(
            agent_type=k,
            name=v["name"],
            description=v["description"],
            capabilities=v["capabilities"],
            keywords=v["keywords"],
            model=OLLAMA_MODEL,
        )
        for k, v in AGENT_CATALOG.items()
        if k != "triage"   # triage is internal
    ]


# ==================== USERS ====================

@app.post("/api/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")
    try:
        db_user = User(
            email=user.email,
            username=user.username,
            password_hash=hashlib.sha256(user.password.encode()).hexdigest(),
            full_name=user.full_name,
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        GovernanceService.log_action(db, db_user.id, "USER_CREATED", "User", f"User {user.email} registered")
        return db_user
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("create_user error: %s", e)
        raise HTTPException(status_code=500, detail="Error creating user")


@app.post("/api/login", response_model=LoginResponse)
async def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user or user.password_hash != hashlib.sha256(credentials.password.encode()).hexdigest():
        raise HTTPException(status_code=401, detail="Invalid credentials")
    GovernanceService.log_action(db, user.id, "USER_LOGIN", "User", f"User {user.email} logged in")
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "token": f"token_{user.id}_{datetime.utcnow().timestamp()}",
    }


@app.get("/api/users", response_model=List[UserResponse])
async def list_users(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    return db.query(User).offset(skip).limit(limit).all()


@app.get("/api/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.put("/api/users/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user_update: UserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user_update.full_name:
        user.full_name = user_update.full_name
    if user_update.is_active is not None:
        user.is_active = user_update.is_active
    user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(user)
    GovernanceService.log_action(db, user_id, "USER_UPDATED", "User", f"User {user_id} updated")
    return user


# ==================== TICKETS ====================

@app.post("/api/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(ticket: TicketCreate, user_id: int = 1, db: Session = Depends(get_db)):
    """Create ticket and auto-route to the best agent based on title + description."""
    # Auto-route using keyword match on title + description
    combined = f"{ticket.title} {ticket.description}".lower()
    assigned = "general"
    for agent_type, info in AGENT_CATALOG.items():
        if agent_type in ("triage", "general"):
            continue
        if any(kw in combined for kw in info["keywords"]):
            assigned = agent_type
            break

    try:
        db_ticket = Ticket(
            user_id=user_id,
            title=ticket.title,
            description=ticket.description,
            priority=ticket.priority,
            status=TicketStatus.OPEN,
            assigned_agent=assigned,
        )
        db.add(db_ticket)
        db.commit()
        db.refresh(db_ticket)
        tid = db_ticket.id

        # ── Event: Ticket created ─────────────────────────────────────
        GovernanceService.record_event(db, tid, "created", "system",
                                       f"Ticket created with priority '{ticket.priority}'.")
        db.add(Message(ticket_id=tid, sender="system", sender_type="system",
                       content=f"Ticket created. Assigned to **{AGENT_CATALOG[assigned]['name']}**.",
                       agent_type=assigned, step="system"))
        db.commit()

        # ── Event: Agent assigned ─────────────────────────────────────
        GovernanceService.record_event(db, tid, "assigned", AGENT_CATALOG[assigned]["name"],
                                       f"Ticket routed to {AGENT_CATALOG[assigned]['name']} based on content analysis.")

        # ── Move to IN_PROGRESS ───────────────────────────────────────
        db_ticket.status = TicketStatus.IN_PROGRESS
        db_ticket.updated_at = datetime.utcnow()
        db.commit()
        GovernanceService.record_event(db, tid, "in_progress", AGENT_CATALOG[assigned]["name"],
                                       f"{AGENT_CATALOG[assigned]['name']} started working on the ticket.")

        # ── Initial agent analysis (LLM call) ─────────────────────────
        initial_response = OllamaService.analyze_ticket(
            agent_type=assigned,
            title=ticket.title,
            description=ticket.description,
            priority=ticket.priority,
        )
        db.add(Message(ticket_id=tid, sender=AGENT_CATALOG[assigned]["name"],
                       sender_type="agent", content=initial_response,
                       agent_type=assigned, step="specialist"))
        GovernanceService.record_event(db, tid, "agent_working", AGENT_CATALOG[assigned]["name"],
                                       "Agent reviewed the ticket and provided an initial response.")

        # ── Resolution check ──────────────────────────────────────────
        auto_resolved = OllamaService.detect_resolution(initial_response)
        if auto_resolved:
            db_ticket.status = TicketStatus.RESOLVED
            db_ticket.resolved_at = datetime.utcnow()
            db_ticket.resolution_summary = initial_response[:500]
            db.add(Message(ticket_id=tid, sender="system", sender_type="system",
                           content="Issue automatically resolved by agent. Please close or reopen if needed.",
                           step="system"))
            GovernanceService.record_event(db, tid, "resolved", AGENT_CATALOG[assigned]["name"],
                                           "Ticket automatically resolved based on agent response.")
        db.commit()

        GovernanceService.update_agent_metrics(db, assigned, resolved=auto_resolved)
        GovernanceService.log_action(db, user_id, "TICKET_CREATED", "Ticket",
                                     f"Ticket #{tid} '{ticket.title}' created → {assigned} → {db_ticket.status}")
        db.refresh(db_ticket)
        return db_ticket
    except Exception as e:
        db.rollback()
        logger.error("create_ticket error: %s", e)
        raise HTTPException(status_code=500, detail="Error creating ticket")


@app.get("/api/tickets", response_model=List[TicketResponse])
async def list_tickets(
    user_id: int = 1,
    ticket_status: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(Ticket).filter(Ticket.user_id == user_id)
    if ticket_status:
        q = q.filter(Ticket.status == ticket_status)
    return q.order_by(Ticket.updated_at.desc()).offset(skip).limit(limit).all()


@app.get("/api/tickets/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.put("/api/tickets/{ticket_id}", response_model=TicketResponse)
async def update_ticket(ticket_id: int, ticket_update: TicketUpdate, user_id: int = 1, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    valid_statuses = {TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED, TicketStatus.CLOSED}
    if ticket_update.status:
        if ticket_update.status not in valid_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
        ticket.status = ticket_update.status
        if ticket_update.status == TicketStatus.RESOLVED and not ticket.resolved_at:
            ticket.resolved_at = datetime.utcnow()
        if ticket_update.status == TicketStatus.CLOSED and not ticket.closed_at:
            ticket.closed_at = datetime.utcnow()

    if ticket_update.priority:
        ticket.priority = ticket_update.priority
    if ticket_update.assigned_agent:
        ticket.assigned_agent = ticket_update.assigned_agent

    ticket.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(ticket)
    GovernanceService.log_action(db, user_id, "TICKET_UPDATED", "Ticket", f"Ticket #{ticket_id} updated to {ticket.status}")
    return ticket


@app.post("/api/tickets/{ticket_id}/close", response_model=TicketResponse)
async def close_ticket(ticket_id: int, user_id: int = 1, db: Session = Depends(get_db)):
    """User confirms resolution and closes the ticket."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket.status == TicketStatus.CLOSED:
        raise HTTPException(status_code=400, detail="Ticket is already closed")

    ticket.status = TicketStatus.CLOSED
    ticket.closed_at = datetime.utcnow()
    if not ticket.resolved_at:
        ticket.resolved_at = datetime.utcnow()
    ticket.updated_at = datetime.utcnow()

    db.add(Message(
        ticket_id=ticket_id,
        sender="system",
        sender_type="system",
        content="Ticket closed by user. Issue confirmed resolved.",
        step="system",
    ))
    db.commit()
    db.refresh(ticket)

    GovernanceService.record_event(db, ticket_id, "closed", "user", "User confirmed resolution and closed the ticket.")
    GovernanceService.log_action(db, user_id, "TICKET_CLOSED", "Ticket", f"Ticket #{ticket_id} closed by user")
    GovernanceService.update_agent_metrics(db, ticket.assigned_agent, resolved=True)
    return ticket


@app.post("/api/tickets/{ticket_id}/reopen", response_model=TicketResponse)
async def reopen_ticket(ticket_id: int, user_id: int = 1, db: Session = Depends(get_db)):
    """Reopen a resolved or closed ticket."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket.status not in (TicketStatus.RESOLVED, TicketStatus.CLOSED):
        raise HTTPException(status_code=400, detail="Only resolved or closed tickets can be reopened")

    ticket.status = TicketStatus.IN_PROGRESS
    ticket.resolved_at = None
    ticket.closed_at = None
    ticket.updated_at = datetime.utcnow()

    db.add(Message(
        ticket_id=ticket_id,
        sender="system",
        sender_type="system",
        content="Ticket reopened by user.",
        step="system",
    ))
    db.commit()
    db.refresh(ticket)

    GovernanceService.record_event(db, ticket_id, "reopened", "user", "Ticket reopened by user — issue not fully resolved.")
    GovernanceService.log_action(db, user_id, "TICKET_REOPENED", "Ticket", f"Ticket #{ticket_id} reopened")
    return ticket


# ==================== CHAT (Multi-Agent Pipeline) ====================

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, user_id: int = 1, db: Session = Depends(get_db)):
    """
    Multi-agent pipeline:
      1. Triage Agent  — classify + route
      2. Specialist Agent — domain response
      3. Resolution Checker — auto-resolve if answer is conclusive
    """
    ticket = db.query(Ticket).filter(Ticket.id == request.ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket.status == TicketStatus.CLOSED:
        raise HTTPException(status_code=400, detail="Cannot message on a closed ticket. Please reopen it first.")

    pipeline_steps: List[AgentStep] = []

    try:
        # Save user message
        db.add(Message(
            ticket_id=ticket.id,
            sender=f"user_{user_id}",
            sender_type="user",
            content=request.message,
        ))

        # ── Step 1: Triage Agent ──────────────────────────────────────
        triage_result = OllamaService.triage(
            message=request.message,
            ticket_title=ticket.title,
            ticket_description=ticket.description,
        )
        agent_type = triage_result["agent_type"]
        triage_summary = triage_result["summary"]

        triage_note = (
            f"Routed to **{AGENT_CATALOG[agent_type]['name']}** | "
            f"Urgency: {triage_result['urgency'].upper()} | {triage_summary}"
        )
        pipeline_steps.append(AgentStep(step="triage", agent_type="triage", content=triage_note))

        db.add(Message(
            ticket_id=ticket.id,
            sender="Triage Agent",
            sender_type="agent",
            content=triage_note,
            agent_type="triage",
            step="triage",
        ))

        # ── Step 2: Specialist Agent ──────────────────────────────────
        # Build conversation history from last 6 messages
        history_msgs = (
            db.query(Message)
            .filter(Message.ticket_id == ticket.id, Message.sender_type.in_(["user", "agent"]))
            .order_by(Message.created_at.desc())
            .limit(6)
            .all()
        )
        history = "\n".join(
            f"{'User' if m.sender_type == 'user' else m.sender}: {m.content}"
            for m in reversed(history_msgs)
        )

        ticket_context = f"Title: {ticket.title} | Description: {ticket.description} | Priority: {ticket.priority}"
        specialist_reply = OllamaService.specialist_response(
            agent_type=agent_type,
            message=request.message,
            ticket_context=ticket_context,
            history=history,
        )
        pipeline_steps.append(AgentStep(step="specialist", agent_type=agent_type, content=specialist_reply))

        db.add(Message(
            ticket_id=ticket.id,
            sender=AGENT_CATALOG[agent_type]["name"],
            sender_type="agent",
            content=specialist_reply,
            agent_type=agent_type,
            step="specialist",
        ))

        # ── Step 3: Resolution Checker ────────────────────────────────
        auto_resolved = OllamaService.detect_resolution(specialist_reply)
        resolution_note = "Response appears to resolve the issue. Ticket marked as resolved." if auto_resolved else "Issue still in progress."
        pipeline_steps.append(AgentStep(step="resolution", agent_type="system", content=resolution_note))

        # ── Update ticket state ───────────────────────────────────────
        if ticket.status == TicketStatus.OPEN:
            ticket.status = TicketStatus.IN_PROGRESS

        if auto_resolved and ticket.status == TicketStatus.IN_PROGRESS:
            ticket.status = TicketStatus.RESOLVED
            ticket.resolved_at = datetime.utcnow()
            ticket.resolution_summary = specialist_reply[:500]
            db.add(Message(
                ticket_id=ticket.id,
                sender="system",
                sender_type="system",
                content="Ticket automatically resolved. Please close or reopen if the issue persists.",
                step="system",
            ))

        ticket.assigned_agent = agent_type
        ticket.updated_at = datetime.utcnow()

        db.commit()

        GovernanceService.record_event(db, ticket.id, "agent_working", AGENT_CATALOG[agent_type]["name"],
                                       f"Responded to user message. Triage: {triage_summary}")
        if auto_resolved:
            GovernanceService.record_event(db, ticket.id, "resolved", AGENT_CATALOG[agent_type]["name"],
                                           "Issue resolved based on follow-up response.")
        GovernanceService.update_agent_metrics(db, agent_type, resolved=auto_resolved)
        GovernanceService.log_action(
            db, user_id, "MESSAGE_SENT", "Ticket",
            f"Ticket #{ticket.id}: {agent_type} responded. Status: {ticket.status}"
        )

        return ChatResponse(
            ticket_id=ticket.id,
            user_message=request.message,
            agent_response=specialist_reply,
            assigned_agent=agent_type,
            ticket_status=ticket.status,
            auto_resolved=auto_resolved,
            triage_summary=triage_summary,
            pipeline_steps=pipeline_steps,
            timestamp=datetime.utcnow(),
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("chat error: %s", e)
        raise HTTPException(status_code=500, detail="Error processing message")


@app.get("/api/tickets/{ticket_id}/messages", response_model=List[MessageResponse])
async def get_ticket_messages(ticket_id: int, db: Session = Depends(get_db)):
    return db.query(Message).filter(Message.ticket_id == ticket_id).order_by(Message.created_at).all()


@app.get("/api/tickets/{ticket_id}/timeline", response_model=List[TicketEventResponse])
async def get_ticket_timeline(ticket_id: int, db: Session = Depends(get_db)):
    """Ordered timeline of all status changes and agent activity for a ticket."""
    return (
        db.query(TicketEvent)
        .filter(TicketEvent.ticket_id == ticket_id)
        .order_by(TicketEvent.timestamp)
        .all()
    )


# ==================== ANALYTICS ====================

@app.get("/api/analytics/agents", response_model=List[AgentMetricsResponse])
async def get_agent_metrics(db: Session = Depends(get_db)):
    return db.query(AgentMetrics).all()


@app.get("/api/analytics/dashboard", response_model=DashboardResponse)
async def get_dashboard(db: Session = Depends(get_db)):
    try:
        total = db.query(Ticket).count()
        open_t = db.query(Ticket).filter(Ticket.status == TicketStatus.OPEN).count()
        inprog = db.query(Ticket).filter(Ticket.status == TicketStatus.IN_PROGRESS).count()
        resolved = db.query(Ticket).filter(Ticket.status == TicketStatus.RESOLVED).count()
        closed = db.query(Ticket).filter(Ticket.status == TicketStatus.CLOSED).count()
        total_users = db.query(User).count()

        resolved_tickets = db.query(Ticket).filter(Ticket.resolved_at.is_not(None)).all()
        if resolved_tickets:
            durations = [
                (t.resolved_at - t.created_at).total_seconds() / 3600
                for t in resolved_tickets
                if t.resolved_at and t.created_at
            ]
            avg_hours = round(sum(durations) / len(durations), 2) if durations else 0.0
        else:
            avg_hours = 0.0

        return DashboardResponse(
            total_tickets=total,
            open_tickets=open_t,
            in_progress_tickets=inprog,
            resolved_tickets=resolved,
            closed_tickets=closed,
            total_users=total_users,
            avg_resolution_hours=avg_hours,
            timestamp=datetime.utcnow(),
        )
    except Exception as e:
        logger.error("get_dashboard error: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


# ==================== AUDIT LOGS ====================

@app.get("/api/audit-logs", response_model=List[AuditLogResponse])
async def get_audit_logs(limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()


@app.get("/api/audit-logs/user/{user_id}", response_model=List[AuditLogResponse])
async def get_user_audit_logs(user_id: int, limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    return (
        db.query(AuditLog)
        .filter(AuditLog.user_id == user_id)
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend:app", host="0.0.0.0", port=8000, reload=True)
