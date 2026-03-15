"""
Customer Support System - Backend with Ollama LLM Integration
Multi-agent routing with real LLM responses and proper ticket lifecycle
"""

from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel, Field, EmailStr, field_validator
from datetime import datetime
import logging
import os
import time
import requests as http_requests
from typing import List, Optional
from dotenv import load_dotenv
import hashlib

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== DATABASE SETUP ====================

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./langgraph_customer_support.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==================== DATABASE MODELS ====================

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
    status = Column(String, default="open")       # open → in_progress → resolved → closed
    priority = Column(String, default="medium")
    assigned_agent = Column(String, default="general")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, index=True)
    sender = Column(String)
    content = Column(Text)
    agent_response = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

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

# ==================== PYDANTIC SCHEMAS ====================

class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    full_name: str

    @field_validator('username')
    @classmethod
    def username_alphanumeric(cls, v):
        if not v.isalnum():
            raise ValueError('Username must be alphanumeric')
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

class ChatResponse(BaseModel):
    ticket_id: int
    user_message: str
    agent_response: str
    assigned_agent: str
    timestamp: datetime

class MessageResponse(BaseModel):
    id: int
    ticket_id: int
    sender: str
    content: str
    agent_response: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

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
    closed_tickets: int
    total_users: int
    avg_resolution_time: float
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

# ==================== AGENT FACTORY ====================

class AgentFactory:
    """Routes messages to the appropriate specialized support agent"""

    AGENT_DEFINITIONS = {
        'technical': {
            'name': 'Technical Support Agent',
            'role': (
                'You are a skilled technical support specialist. Help users resolve software bugs, '
                'errors, crashes, configuration issues, and technical problems. Ask clarifying questions '
                'when needed and provide step-by-step solutions.'
            ),
            'keywords': ['error', 'bug', 'crash', 'not working', 'issue', 'problem', 'technical',
                         'broken', 'fail', 'exception', 'install', 'configure', 'setup', 'code']
        },
        'billing': {
            'name': 'Billing Support Agent',
            'role': (
                'You are a billing and payments specialist. Help users with payment issues, invoices, '
                'charges, refunds, subscription management, and pricing questions. Be transparent and '
                'empathetic about financial concerns.'
            ),
            'keywords': ['payment', 'invoice', 'billing', 'charge', 'refund', 'subscription',
                         'price', 'cost', 'fee', 'money', 'credit', 'debit', 'transaction', 'receipt']
        },
        'hr': {
            'name': 'HR Support Agent',
            'role': (
                'You are an HR support specialist. Help employees with questions about benefits, '
                'leave policies, vacation, employment contracts, payroll, and HR procedures. '
                'Provide accurate policy information and guide employees through HR processes.'
            ),
            'keywords': ['benefits', 'leave', 'vacation', 'employment', 'hr', 'payroll',
                         'salary', 'employee', 'time off', 'policy', 'onboarding', 'offboarding']
        },
        'sales': {
            'name': 'Sales Support Agent',
            'role': (
                'You are a sales support specialist. Help prospects and customers with product '
                'information, pricing, demos, trial requests, and purchase decisions. Be helpful '
                'and informative without being pushy.'
            ),
            'keywords': ['pricing', 'product', 'demo', 'sales', 'buy', 'purchase', 'plan',
                         'upgrade', 'trial', 'discount', 'quote', 'feature', 'compare']
        },
        'security': {
            'name': 'Security Support Agent',
            'role': (
                'You are a security support specialist. Help users with account security, password '
                'resets, fraud prevention, suspicious activity, and data breach concerns. Take all '
                'security concerns seriously and provide clear protective actions.'
            ),
            'keywords': ['security', 'password', 'account', 'fraud', 'hack', 'breach',
                         'suspicious', 'unauthorized', 'phishing', 'scam', '2fa', 'mfa', 'locked']
        },
        'general': {
            'name': 'General Support Agent',
            'role': (
                'You are a helpful general support agent. Assist users with any questions or issues '
                'and route complex issues to the appropriate specialized team when needed.'
            ),
            'keywords': []
        }
    }

    @staticmethod
    def route_to_agent(message: str) -> str:
        """Route message to appropriate agent based on keywords"""
        message_lower = message.lower()
        for agent_type, info in AgentFactory.AGENT_DEFINITIONS.items():
            if agent_type == 'general':
                continue
            for keyword in info['keywords']:
                if keyword in message_lower:
                    return agent_type
        return 'general'

# ==================== OLLAMA SERVICE ====================

class OllamaService:
    """LLM responses via local Ollama instance"""
    BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "")

    @staticmethod
    def get_available_models() -> List[str]:
        """List models available in Ollama"""
        try:
            response = http_requests.get(f"{OllamaService.BASE_URL}/api/tags", timeout=3)
            if response.status_code == 200:
                models = response.json().get("models", [])
                return [m["name"] for m in models]
        except Exception as e:
            logger.warning(f"Ollama not reachable at {OllamaService.BASE_URL}: {e}")
        return []

    # Preference order for auto-selection when OLLAMA_MODEL is not set
    PREFERRED_ORDER = [
        "llama3.2:latest",
        "llama3.1:latest",
        "gemma2:2b",
        "gemma3:latest",
        "phi3:mini-4k",
        "mistral:latest",
        "deepseek-r1:latest",
        "llama3.2-vision:latest",
        "codellama:latest",
        "medllama2:latest",
        "llava:latest",
    ]

    @staticmethod
    def get_preferred_model() -> Optional[str]:
        """Return OLLAMA_MODEL env var, or pick best available from preference list"""
        if OllamaService.DEFAULT_MODEL:
            return OllamaService.DEFAULT_MODEL
        available = OllamaService.get_available_models()
        if not available:
            return None
        # Pick highest-ranked model from preference list that is installed
        for preferred in OllamaService.PREFERRED_ORDER:
            if preferred in available:
                return preferred
        # Fallback: first available (excludes embedding-only models)
        non_embed = [m for m in available if "minilm" not in m.lower() and "embed" not in m.lower()]
        return non_embed[0] if non_embed else available[0]

    @staticmethod
    def chat(model: str, messages: List[dict]) -> Optional[str]:
        """Send conversation to Ollama /api/chat and return assistant reply"""
        try:
            payload = {"model": model, "messages": messages, "stream": False}
            response = http_requests.post(
                f"{OllamaService.BASE_URL}/api/chat",
                json=payload,
                timeout=120
            )
            if response.status_code == 200:
                content = response.json().get("message", {}).get("content", "").strip()
                return content if content else None
            logger.error(f"Ollama returned status {response.status_code}: {response.text[:200]}")
        except Exception as e:
            logger.error(f"Ollama chat error: {e}")
        return None

# ==================== GOVERNANCE SERVICE ====================

class GovernanceService:
    """Audit logging and agent metrics tracking"""

    @staticmethod
    def log_action(db: Session, user_id: Optional[int], action: str, resource: str, details: str):
        try:
            db.add(AuditLog(user_id=user_id, action=action, resource=resource, details=details))
            db.commit()
        except Exception as e:
            logger.error(f"Audit log error: {e}")
            db.rollback()

    @staticmethod
    def update_agent_metrics(db: Session, agent_name: str, response_time: float = 0.0, resolved: bool = False):
        try:
            metrics = db.query(AgentMetrics).filter(AgentMetrics.agent_name == agent_name).first()
            if not metrics:
                metrics = AgentMetrics(agent_name=agent_name)
                db.add(metrics)
            metrics.total_interactions += 1
            if resolved:
                metrics.resolved_tickets += 1
            if response_time > 0 and metrics.total_interactions > 0:
                # Running average
                n = metrics.total_interactions
                metrics.avg_response_time = (metrics.avg_response_time * (n - 1) + response_time) / n
            metrics.last_updated = datetime.utcnow()
            db.commit()
        except Exception as e:
            logger.error(f"Metrics update error: {e}")
            db.rollback()

# ==================== FASTAPI APP ====================

app = FastAPI(
    title="Customer Support System",
    description="Multi-agent customer support with Ollama LLM integration",
    version="2.0.0"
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

# ==================== ENDPOINTS ====================

@app.get("/health")
async def health_check():
    model = OllamaService.get_preferred_model()
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow(),
        "service": "customer-support",
        "llm": {"available": model is not None, "model": model or "not configured"}
    }

# ---- System Status ----

@app.get("/api/system/status")
async def get_system_status(db: Session = Depends(get_db)):
    """Dashboard-friendly system status with stats"""
    try:
        model = OllamaService.get_preferred_model()
        return {
            "status": "healthy",
            "llm_model": model or "unavailable (Ollama not running)",
            "stats": {
                "total_users": db.query(User).count(),
                "total_tickets": db.query(Ticket).count(),
                "total_messages": db.query(Message).count(),
                "active_agents": len(AgentFactory.AGENT_DEFINITIONS),
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ---- Ollama Models ----

@app.get("/api/ollama/models")
async def get_ollama_models():
    """List available Ollama models"""
    models = OllamaService.get_available_models()
    return {
        "models": models,
        "preferred": OllamaService.get_preferred_model(),
        "available": len(models) > 0
    }

# ---- Users ----

@app.post("/api/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    try:
        if db.query(User).filter(User.email == user.email).first():
            raise HTTPException(status_code=400, detail="Email already registered")
        if db.query(User).filter(User.username == user.username).first():
            raise HTTPException(status_code=400, detail="Username already taken")
        password_hash = hashlib.sha256(user.password.encode()).hexdigest()
        db_user = User(
            email=user.email, username=user.username,
            password_hash=password_hash, full_name=user.full_name
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        GovernanceService.log_action(db, db_user.id, "USER_CREATED", "User", f"Registered: {user.email}")
        return db_user
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"create_user error: {e}")
        raise HTTPException(status_code=500, detail="Error creating user")

# Alias — frontend may call /api/users/register
@app.post("/api/users/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(user: UserCreate, db: Session = Depends(get_db)):
    return await create_user(user, db)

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
    if user_update.full_name is not None:
        user.full_name = user_update.full_name
    if user_update.is_active is not None:
        user.is_active = user_update.is_active
    user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(user)
    GovernanceService.log_action(db, user_id, "USER_UPDATED", "User", f"User {user_id} updated")
    return user

# ---- Login ----

def _do_login(credentials: LoginRequest, db: Session) -> dict:
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if user.password_hash != hashlib.sha256(credentials.password.encode()).hexdigest():
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    GovernanceService.log_action(db, user.id, "USER_LOGIN", "User", f"Login: {user.email}")
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "token": f"token_{user.id}_{int(datetime.utcnow().timestamp())}"
    }

@app.post("/api/login", response_model=LoginResponse)
async def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    return _do_login(credentials, db)

# Alias — frontend calls /api/users/login
@app.post("/api/users/login", response_model=LoginResponse)
async def user_login(credentials: LoginRequest, db: Session = Depends(get_db)):
    return _do_login(credentials, db)

# ---- Tickets ----

@app.post("/api/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    ticket: TicketCreate,
    user_id: int = Query(1, description="ID of the logged-in user"),
    db: Session = Depends(get_db)
):
    try:
        db_ticket = Ticket(
            user_id=user_id,
            title=ticket.title,
            description=ticket.description,
            priority=ticket.priority,
            status="open",
            assigned_agent="general"
        )
        db.add(db_ticket)
        db.commit()
        db.refresh(db_ticket)
        GovernanceService.log_action(
            db, user_id, "TICKET_CREATED", "Ticket",
            f"Ticket #{db_ticket.id}: {ticket.title} [{ticket.priority}]"
        )
        return db_ticket
    except Exception as e:
        db.rollback()
        logger.error(f"create_ticket error: {e}")
        raise HTTPException(status_code=500, detail="Error creating ticket")

@app.get("/api/tickets", response_model=List[TicketResponse])
async def list_tickets(
    user_id: int = Query(1),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return (
        db.query(Ticket)
        .filter(Ticket.user_id == user_id)
        .order_by(Ticket.updated_at.desc())
        .offset(skip).limit(limit).all()
    )

@app.get("/api/tickets/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket

@app.put("/api/tickets/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: int,
    ticket_update: TicketUpdate,
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        if ticket_update.status:
            allowed = {"open", "in_progress", "resolved", "closed"}
            if ticket_update.status not in allowed:
                raise HTTPException(status_code=400, detail=f"Status must be one of {allowed}")
            ticket.status = ticket_update.status
        if ticket_update.priority:
            ticket.priority = ticket_update.priority
        if ticket_update.assigned_agent:
            ticket.assigned_agent = ticket_update.assigned_agent
        ticket.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(ticket)
        GovernanceService.log_action(
            db, user_id, "TICKET_UPDATED", "Ticket",
            f"Ticket #{ticket_id} → status={ticket.status}"
        )
        return ticket
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"update_ticket error: {e}")
        raise HTTPException(status_code=500, detail="Error updating ticket")

# ---- Chat ----

@app.post("/api/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """
    Send a message on a ticket and get an LLM-powered agent response.
    Ticket lifecycle: open → in_progress (on first message).
    """
    try:
        ticket = db.query(Ticket).filter(Ticket.id == request.ticket_id).first()
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        if ticket.status == "closed":
            raise HTTPException(status_code=400, detail="Cannot send messages to a closed ticket. Please open a new ticket.")

        # Route to specialized agent
        agent_type = AgentFactory.route_to_agent(request.message)
        agent_info = AgentFactory.AGENT_DEFINITIONS[agent_type]

        # Load conversation history for context
        history = (
            db.query(Message)
            .filter(Message.ticket_id == request.ticket_id)
            .order_by(Message.created_at)
            .all()
        )

        # Build prompt messages for Ollama
        system_prompt = (
            f"{agent_info['role']}\n\n"
            f"Ticket context:\n"
            f"  Title: {ticket.title}\n"
            f"  Description: {ticket.description}\n"
            f"  Priority: {ticket.priority}\n"
            f"  Status: {ticket.status}\n\n"
            f"Respond professionally and concisely. Ask for more details if needed to resolve the issue."
        )
        messages = [{"role": "system", "content": system_prompt}]
        for msg in history:
            messages.append({"role": "user", "content": msg.content})
            if msg.agent_response:
                messages.append({"role": "assistant", "content": msg.agent_response})
        messages.append({"role": "user", "content": request.message})

        # Call Ollama LLM
        start_time = time.time()
        model = OllamaService.get_preferred_model()
        agent_response = None

        if model:
            agent_response = OllamaService.chat(model, messages)
            if agent_response:
                logger.info(f"Ollama [{model}] responded for ticket #{request.ticket_id} via {agent_type} agent")

        # Graceful fallback when Ollama is unavailable
        if not agent_response:
            agent_response = (
                f"Thank you for contacting {agent_info['name']}. "
                f"I've received your message about \"{ticket.title}\". "
                f"Our team is reviewing your issue. "
                f"Please include any additional details, error messages, or screenshots that might help us resolve this faster."
            )
            logger.warning(f"Ollama unavailable — using fallback response for ticket #{request.ticket_id}")

        response_time = time.time() - start_time

        # Persist message
        db.add(Message(
            ticket_id=request.ticket_id,
            sender=f"user_{user_id}",
            content=request.message,
            agent_response=agent_response
        ))

        # Ticket lifecycle: open → in_progress on first user message
        if ticket.status == "open":
            ticket.status = "in_progress"
        ticket.assigned_agent = agent_type
        ticket.updated_at = datetime.utcnow()

        db.commit()

        GovernanceService.update_agent_metrics(db, agent_type, response_time=response_time)
        GovernanceService.log_action(
            db, user_id, "MESSAGE_SENT", "Ticket",
            f"Ticket #{request.ticket_id} | agent={agent_type} | model={model or 'fallback'} | {response_time:.2f}s"
        )

        return {
            "ticket_id": request.ticket_id,
            "user_message": request.message,
            "agent_response": agent_response,
            "assigned_agent": agent_type,
            "timestamp": datetime.utcnow()
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"chat error: {e}")
        raise HTTPException(status_code=500, detail="Error processing message")

@app.get("/api/tickets/{ticket_id}/messages", response_model=List[MessageResponse])
async def get_ticket_messages(ticket_id: int, db: Session = Depends(get_db)):
    return (
        db.query(Message)
        .filter(Message.ticket_id == ticket_id)
        .order_by(Message.created_at)
        .all()
    )

# ---- Analytics ----

@app.get("/api/analytics/agents", response_model=List[AgentMetricsResponse])
async def get_agent_metrics(db: Session = Depends(get_db)):
    return db.query(AgentMetrics).all()

@app.get("/api/analytics/dashboard", response_model=DashboardResponse)
async def get_dashboard(db: Session = Depends(get_db)):
    total = db.query(Ticket).count()
    open_count = db.query(Ticket).filter(Ticket.status == "open").count()
    return {
        "total_tickets": total,
        "open_tickets": open_count,
        "closed_tickets": total - open_count,
        "total_users": db.query(User).count(),
        "avg_resolution_time": 24.5,
        "timestamp": datetime.utcnow()
    }

# ---- Audit Logs ----

@app.get("/api/audit-logs", response_model=List[AuditLogResponse])
async def get_audit_logs(limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()

@app.get("/api/audit-logs/user/{user_id}", response_model=List[AuditLogResponse])
async def get_user_audit_logs(user_id: int, limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    return (
        db.query(AuditLog)
        .filter(AuditLog.user_id == user_id)
        .order_by(AuditLog.timestamp.desc())
        .limit(limit).all()
    )

# Alias with wrapped format — used by frontend analytics/governance pages
@app.get("/api/analytics/audit-logs")
async def get_analytics_audit_logs(limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
    return {
        "logs": [
            {
                "id": log.id,
                "user_id": log.user_id,
                "action": log.action,
                "resource": log.resource,
                "details": log.details,
                "timestamp": log.timestamp.isoformat()
            }
            for log in logs
        ]
    }

if __name__ == "__main__":
    import uvicorn
    import warnings
    warnings.filterwarnings("ignore", category=UserWarning)
    port = int(os.getenv("API_PORT", 8001))
    # Pass app as import string so uvicorn reload mode works correctly
    uvicorn.run("backend:app", host="0.0.0.0", port=port, reload=True)
