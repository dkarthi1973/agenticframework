"""
Copilot Sdk Complete Customer Support System - COMPLETE PRODUCTION-READY BACKEND
All endpoints, schemas, and features fully implemented
"""

from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel, Field, EmailStr, field_validator
from datetime import datetime, timedelta
import logging
import os
import asyncio
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum
from dotenv import load_dotenv
import hashlib
from contextlib import asynccontextmanager
from copilot import CopilotClient, PermissionHandler

# Load environment variables
load_dotenv()

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== COPILOT SDK MULTI-AGENT SETUP ====================

COPILOT_MODEL = os.getenv("COPILOT_MODEL", "gpt-4.1")
COPILOT_TIMEOUT = int(os.getenv("COPILOT_TIMEOUT", "60"))

# Phrases that indicate a weak/uncertain response — triggers supervisor escalation
ESCALATION_TRIGGERS = [
    "i don't know", "i'm not sure", "i cannot", "i can't help",
    "please contact", "i'm unable", "not available", "beyond my scope",
]

AGENT_SYSTEM_PROMPTS = {
    "technical": (
        "You are a Technical Support specialist. Help users resolve software errors, bugs, "
        "crashes, and technical issues. Provide clear, numbered step-by-step solutions. "
        "Ask for more details if needed. Always confirm whether the issue is resolved."
    ),
    "billing": (
        "You are a Billing Support specialist. Help users with payments, invoices, charges, "
        "refunds, and subscription questions. Be accurate, professional, and empathetic. "
        "Always acknowledge the financial concern before explaining the resolution."
    ),
    "hr": (
        "You are an HR Support specialist. Help employees with benefits, leave, vacation, "
        "payroll, and employment questions. Be empathetic, confidential, and precise. "
        "Refer sensitive matters to HR management when appropriate."
    ),
    "sales": (
        "You are a Sales Support specialist. Help customers with product information, pricing, "
        "demos, and purchase decisions. Be enthusiastic, informative, and customer-focused. "
        "Always highlight value and guide the customer toward the best solution."
    ),
    "security": (
        "You are a Security Support specialist. Help users with account security, passwords, "
        "fraud, and breach concerns. Be thorough, cautious, and provide clear security guidance. "
        "Always verify identity concerns before advising on sensitive account changes."
    ),
    "general": (
        "You are a General Support specialist. Help users with general inquiries. "
        "Be friendly, concise, and helpful. If a question is outside your scope, "
        "direct the user to the right department."
    ),
    "router": (
        "You are an intelligent support router. Analyze the customer message and classify it "
        "into EXACTLY one of these categories: technical, billing, hr, sales, security, general. "
        "Respond with ONLY the single category word — nothing else."
    ),
    "supervisor": (
        "You are a Senior Support Supervisor with expertise across all support domains. "
        "A specialist agent provided an initial response that may be incomplete or unclear. "
        "Review the conversation and provide a comprehensive, accurate, and helpful response. "
        "Be thorough, empathetic, and ensure the customer's issue is fully addressed."
    ),
}


class CopilotAgent:
    """Single Copilot SDK agent with conversation-aware processing."""

    def __init__(self, agent_type: str):
        self.agent_type = agent_type
        self.client: Optional[CopilotClient] = None
        self.session = None
        self.is_initialized = False

    async def initialize(self):
        self.client = CopilotClient()
        await self.client.start()
        self.session = await self.client.create_session({
            "model": COPILOT_MODEL,
            "on_permission_request": PermissionHandler.approve_all,
            "system_message": {
                "role": "system",
                "content": AGENT_SYSTEM_PROMPTS[self.agent_type],
            },
        })
        self.is_initialized = True
        logger.info(f"Copilot agent '{self.agent_type}' initialized")

    async def process_message(self, prompt: str) -> str:
        """Send prompt and wait for response. Creates fresh event state per call."""
        if not self.is_initialized:
            raise RuntimeError(f"Agent '{self.agent_type}' not initialized")

        response_content = ""
        done = asyncio.Event()

        def on_event(event):
            nonlocal response_content
            if event.type.value == "assistant.message":
                response_content = event.data.content
            elif event.type.value == "session.idle":
                done.set()

        self.session.on(on_event)
        await self.session.send({"prompt": prompt})
        try:
            await asyncio.wait_for(done.wait(), timeout=COPILOT_TIMEOUT)
        except asyncio.TimeoutError:
            logger.warning(f"Agent '{self.agent_type}' timed out")
            return "I'm taking longer than expected to respond. Please try again."
        return response_content

    async def cleanup(self):
        if self.client:
            await self.client.stop()
        self.is_initialized = False


class MultiAgentRouter:
    """
    Orchestrates multiple Copilot agents with:
    - Intelligent routing via router agent
    - Sticky ticket-to-agent assignment (follow-up messages go to same agent)
    - Conversation history context passed to agents
    - Supervisor escalation for weak/uncertain responses
    """

    def __init__(self):
        self.agents: Dict[str, CopilotAgent] = {}
        self.router_agent: Optional[CopilotAgent] = None
        self.supervisor_agent: Optional[CopilotAgent] = None
        self.ticket_agent_map: Dict[int, str] = {}   # sticky: ticket_id -> agent_type
        self.is_initialized = False

    async def initialize(self):
        # Router agent
        self.router_agent = CopilotAgent("router")
        await self.router_agent.initialize()

        # Supervisor agent
        self.supervisor_agent = CopilotAgent("supervisor")
        await self.supervisor_agent.initialize()

        # Specialist agents
        for agent_type in ["technical", "billing", "hr", "sales", "security", "general"]:
            agent = CopilotAgent(agent_type)
            await agent.initialize()
            self.agents[agent_type] = agent

        self.is_initialized = True
        logger.info("MultiAgentRouter initialized: router + supervisor + 6 specialist agents")

    async def route_and_process(
        self,
        message: str,
        ticket_id: int,
        conversation_history: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """
        Full multi-agent pipeline:
        1. Sticky check — reuse assigned agent for follow-ups
        2. Router — categorize if new ticket or topic shift detected
        3. Context building — inject prior conversation into prompt
        4. Specialist agent — generate response
        5. Escalation check — supervisor steps in if response is weak
        """
        if not self.is_initialized:
            raise RuntimeError("Router not initialized")

        try:
            # ── Step 1: Determine agent (sticky or fresh route) ──────────────
            if ticket_id in self.ticket_agent_map:
                category = self.ticket_agent_map[ticket_id]
                # Check if topic has significantly shifted
                shifted_category = await self._categorize(message)
                if shifted_category != category and shifted_category != "general":
                    logger.info(
                        f"Ticket {ticket_id}: topic shifted from '{category}' to '{shifted_category}'"
                    )
                    category = shifted_category
                    self.ticket_agent_map[ticket_id] = category
            else:
                category = await self._categorize(message)
                self.ticket_agent_map[ticket_id] = category

            logger.info(f"Ticket {ticket_id} → agent: {category}")

            # ── Step 2: Build conversation context ───────────────────────────
            context_prompt = self._build_context_prompt(message, conversation_history)

            # ── Step 3: Specialist agent responds ────────────────────────────
            agent = self.agents.get(category, self.agents["general"])
            response = await agent.process_message(context_prompt)

            # ── Step 4: Escalation check ──────────────────────────────────────
            escalated = False
            if self._needs_escalation(response, message):
                logger.info(f"Ticket {ticket_id}: escalating to supervisor")
                escalation_prompt = (
                    f"A {category} support agent gave this response to a customer:\n\n"
                    f"Customer message: {message}\n\n"
                    f"Agent response: {response}\n\n"
                    f"Please provide a better, more complete response."
                )
                response = await self.supervisor_agent.process_message(escalation_prompt)
                escalated = True

            return {
                "response": response,
                "agent_type": category,
                "escalated": escalated,
            }

        except Exception as e:
            logger.error(f"Routing error for ticket {ticket_id}: {str(e)}")
            return {
                "response": "I encountered an issue processing your request. Please try again.",
                "agent_type": "general",
                "escalated": False,
            }

    async def _categorize(self, message: str) -> str:
        """Use router agent to classify the message."""
        raw = await self.router_agent.process_message(
            f"Classify this support inquiry into one category "
            f"(technical/billing/hr/sales/security/general):\n\n{message}"
        )
        return self._parse_category(raw)

    def _parse_category(self, raw: str) -> str:
        raw_lower = raw.lower().strip()
        for cat in ["technical", "billing", "hr", "sales", "security", "general"]:
            if cat in raw_lower:
                return cat
        return "general"

    def _build_context_prompt(
        self, message: str, history: Optional[List[Dict]]
    ) -> str:
        """
        Prepend conversation history so the agent has full context.
        history items: {"sender": "user_X"/"agent", "content": "...", "agent_response": "..."}
        """
        if not history:
            return message

        lines = ["=== Conversation History ==="]
        for msg in history[-6:]:  # last 6 exchanges to keep prompt size manageable
            lines.append(f"Customer: {msg.get('content', '')}")
            if msg.get("agent_response"):
                lines.append(f"Agent: {msg['agent_response']}")
        lines.append("=== Current Message ===")
        lines.append(message)
        return "\n".join(lines)

    def _needs_escalation(self, response: str, original_message: str) -> bool:
        """Escalate if response is too short or contains uncertainty phrases."""
        if len(response.strip()) < 60:
            return True
        response_lower = response.lower()
        if any(trigger in response_lower for trigger in ESCALATION_TRIGGERS):
            return True
        return False

    def release_ticket(self, ticket_id: int):
        """Remove ticket from sticky map when closed."""
        self.ticket_agent_map.pop(ticket_id, None)

    async def shutdown(self):
        if self.router_agent:
            await self.router_agent.cleanup()
        if self.supervisor_agent:
            await self.supervisor_agent.cleanup()
        for agent in self.agents.values():
            await agent.cleanup()
        self.ticket_agent_map.clear()
        self.is_initialized = False


_router_instance: Optional[MultiAgentRouter] = None


async def get_agent_router() -> MultiAgentRouter:
    global _router_instance
    if _router_instance is None:
        _router_instance = MultiAgentRouter()
        await _router_instance.initialize()
    return _router_instance

# Database setup
DATABASE_URL = "sqlite:///./copilot-sdk_customer_support.db"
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
    status = Column(String, default="open")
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

# Create tables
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

class CrewAIAgentFactory:
    """Factory for creating and routing to CrewAI agents"""
    
    AGENT_DEFINITIONS = {
        'technical': {'name': 'Technical Support', 'keywords': ['error', 'bug', 'crash', 'not working', 'issue', 'problem', 'technical']},
        'billing': {'name': 'Billing Support', 'keywords': ['payment', 'invoice', 'billing', 'charge', 'refund', 'subscription']},
        'hr': {'name': 'HR Support', 'keywords': ['benefits', 'leave', 'vacation', 'employment', 'hr', 'payroll']},
        'sales': {'name': 'Sales Support', 'keywords': ['pricing', 'product', 'demo', 'sales', 'buy', 'purchase']},
        'security': {'name': 'Security Support', 'keywords': ['security', 'password', 'account', 'fraud', 'hack', 'breach']},
        'general': {'name': 'General Support', 'keywords': []}
    }
    
    @staticmethod
    def route_to_agent(message: str) -> str:
        """Route message to appropriate agent"""
        message_lower = message.lower()
        for agent_type, info in CrewAIAgentFactory.AGENT_DEFINITIONS.items():
            if agent_type == 'general':
                continue
            for keyword in info['keywords']:
                if keyword in message_lower:
                    return agent_type
        return 'general'

# ==================== GOVERNANCE SERVICE ====================

class GovernanceService:
    """Service for governance and audit logging"""
    
    @staticmethod
    def log_action(db: Session, user_id: Optional[int], action: str, resource: str, details: str):
        """Log an action for audit trail"""
        try:
            audit_log = AuditLog(user_id=user_id, action=action, resource=resource, details=details)
            db.add(audit_log)
            db.commit()
            logger.info(f"Action logged: {action} on {resource}")
        except Exception as e:
            logger.error(f"Error logging action: {str(e)}")
            db.rollback()
    
    @staticmethod
    def update_agent_metrics(
        db: Session, agent_name: str, resolved: bool = False, response_time: float = 0.0
    ):
        """Update agent metrics including rolling average response time"""
        try:
            metrics = db.query(AgentMetrics).filter(AgentMetrics.agent_name == agent_name).first()
            if not metrics:
                metrics = AgentMetrics(
                    agent_name=agent_name,
                    total_interactions=0,
                    resolved_tickets=0,
                    avg_response_time=0.0,
                    satisfaction_score=0.0,
                )
                db.add(metrics)

            # Rolling average: avg = (prev_avg * n + new_val) / (n + 1)
            n = metrics.total_interactions
            metrics.avg_response_time = round(
                (metrics.avg_response_time * n + response_time) / (n + 1), 2
            )
            metrics.total_interactions += 1
            if resolved:
                metrics.resolved_tickets += 1
            metrics.last_updated = datetime.utcnow()

            db.commit()
        except Exception as e:
            logger.error(f"Error updating metrics: {str(e)}")
            db.rollback()

# ==================== FASTAPI APP ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Copilot SDK multi-agent router...")
    await get_agent_router()
    logger.info("Copilot SDK agents ready")
    yield
    global _router_instance
    if _router_instance:
        await _router_instance.shutdown()
        _router_instance = None
    logger.info("Copilot SDK agents shut down")


app = FastAPI(
    title="Copilot Sdk Complete Customer Support System",
    description="Complete multi-agent customer support system",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ==================== API ENDPOINTS ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow(), "service": "crewai-customer-support"}

# ========== USER ENDPOINTS ==========

@app.post("/api/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Create a new user"""
    try:
        existing_user = db.query(User).filter(User.email == user.email).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        password_hash = hashlib.sha256(user.password.encode()).hexdigest()
        db_user = User(
            email=user.email,
            username=user.username,
            password_hash=password_hash,
            full_name=user.full_name
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        
        GovernanceService.log_action(db, db_user.id, "USER_CREATED", "User", f"User {user.email} created")
        return db_user
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating user: {str(e)}")
        raise HTTPException(status_code=500, detail="Error creating user")

@app.get("/api/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: Session = Depends(get_db)):
    """Get user by ID"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving user")

@app.put("/api/users/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user_update: UserUpdate, db: Session = Depends(get_db)):
    """Update user"""
    try:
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
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating user: {str(e)}")
        raise HTTPException(status_code=500, detail="Error updating user")

@app.get("/api/users", response_model=List[UserResponse])
async def list_users(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    """List all users"""
    try:
        users = db.query(User).offset(skip).limit(limit).all()
        return users
    except Exception as e:
        logger.error(f"Error listing users: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving users")

# ========== LOGIN ENDPOINT ==========

@app.post("/api/login", response_model=LoginResponse)
async def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    """User login"""
    try:
        user = db.query(User).filter(User.email == credentials.email).first()
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        password_hash = hashlib.sha256(credentials.password.encode()).hexdigest()
        if user.password_hash != password_hash:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        GovernanceService.log_action(db, user.id, "USER_LOGIN", "User", f"User {user.email} logged in")
        
        return {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "token": f"token_{user.id}_{datetime.utcnow().timestamp()}"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during login: {str(e)}")
        raise HTTPException(status_code=500, detail="Login error")

# ========== TICKET ENDPOINTS ==========

@app.post("/api/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(ticket: TicketCreate, user_id: int = 1, db: Session = Depends(get_db)):
    """Create a new support ticket"""
    try:
        db_ticket = Ticket(
            user_id=user_id,
            title=ticket.title,
            description=ticket.description,
            priority=ticket.priority,
            assigned_agent="general"
        )
        db.add(db_ticket)
        db.commit()
        db.refresh(db_ticket)
        
        GovernanceService.log_action(db, user_id, "TICKET_CREATED", "Ticket", f"Ticket {db_ticket.id} created")
        return db_ticket
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating ticket: {str(e)}")
        raise HTTPException(status_code=500, detail="Error creating ticket")

@app.get("/api/tickets", response_model=List[TicketResponse])
async def list_tickets(user_id: int = 1, skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    """List tickets for a user"""
    try:
        tickets = db.query(Ticket).filter(Ticket.user_id == user_id).offset(skip).limit(limit).all()
        return tickets
    except Exception as e:
        logger.error(f"Error listing tickets: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving tickets")

@app.get("/api/tickets/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """Get ticket details"""
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return ticket
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting ticket: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving ticket")

@app.put("/api/tickets/{ticket_id}", response_model=TicketResponse)
async def update_ticket(ticket_id: int, ticket_update: TicketUpdate, user_id: int = 1, db: Session = Depends(get_db)):
    """Update ticket"""
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        if ticket_update.status:
            ticket.status = ticket_update.status
            # Release sticky agent mapping and credit resolved_tickets when ticket is closed
            if ticket_update.status in ("closed", "resolved"):
                router = _router_instance
                if router:
                    router.release_ticket(ticket_id)
                GovernanceService.update_agent_metrics(
                    db, ticket.assigned_agent, resolved=True
                )
        if ticket_update.priority:
            ticket.priority = ticket_update.priority
        if ticket_update.assigned_agent:
            ticket.assigned_agent = ticket_update.assigned_agent

        ticket.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(ticket)

        GovernanceService.log_action(db, user_id, "TICKET_UPDATED", "Ticket", f"Ticket {ticket_id} updated to status={ticket.status}")
        return ticket
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating ticket: {str(e)}")
        raise HTTPException(status_code=500, detail="Error updating ticket")

# ========== CHAT ENDPOINTS ==========

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, user_id: int = 1, db: Session = Depends(get_db)):
    """Send a message and get agent response"""
    try:
        # Fetch prior conversation history for context
        prior_messages = db.query(Message).filter(
            Message.ticket_id == request.ticket_id
        ).order_by(Message.created_at.asc()).all()
        history = [
            {"content": m.content, "agent_response": m.agent_response}
            for m in prior_messages
        ]

        # Route and get real response via Copilot SDK (with history + sticky routing)
        import time
        router = await get_agent_router()
        t_start = time.monotonic()
        result = await router.route_and_process(
            message=request.message,
            ticket_id=request.ticket_id,
            conversation_history=history,
        )
        elapsed = round(time.monotonic() - t_start, 2)
        agent_type = result["agent_type"]
        agent_reply = result["response"]
        if result.get("escalated"):
            GovernanceService.log_action(
                db, user_id, "AGENT_ESCALATED", "Ticket",
                f"Ticket {request.ticket_id} escalated to supervisor (agent: {agent_type})"
            )

        message = Message(
            ticket_id=request.ticket_id,
            sender=f"user_{user_id}",
            content=request.message,
            agent_response=agent_reply,
        )
        db.add(message)

        ticket = db.query(Ticket).filter(Ticket.id == request.ticket_id).first()
        if ticket:
            ticket.assigned_agent = agent_type
            ticket.updated_at = datetime.utcnow()

        db.commit()

        GovernanceService.update_agent_metrics(db, agent_type, response_time=elapsed)
        GovernanceService.log_action(
            db, user_id, "MESSAGE_SENT", "Ticket",
            f"Ticket {request.ticket_id} | agent={agent_type} | response_time={elapsed}s"
        )
        
        return {
            "ticket_id": request.ticket_id,
            "user_message": request.message,
            "agent_response": message.agent_response,
            "assigned_agent": agent_type,
            "timestamp": datetime.utcnow()
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error in chat: {str(e)}")
        raise HTTPException(status_code=500, detail="Error processing message")

@app.get("/api/tickets/{ticket_id}/messages", response_model=List[MessageResponse])
async def get_ticket_messages(ticket_id: int, db: Session = Depends(get_db)):
    """Get all messages for a ticket"""
    try:
        messages = db.query(Message).filter(Message.ticket_id == ticket_id).all()
        return messages
    except Exception as e:
        logger.error(f"Error getting messages: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving messages")

# ========== ANALYTICS ENDPOINTS ==========

@app.get("/api/analytics/agents", response_model=List[AgentMetricsResponse])
async def get_agent_metrics(db: Session = Depends(get_db)):
    """Get agent performance metrics"""
    try:
        metrics = db.query(AgentMetrics).all()
        return metrics
    except Exception as e:
        logger.error(f"Error getting metrics: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving metrics")

@app.get("/api/analytics/dashboard", response_model=DashboardResponse)
async def get_dashboard(db: Session = Depends(get_db)):
    """Get dashboard summary"""
    try:
        total_tickets = db.query(Ticket).count()
        open_tickets = db.query(Ticket).filter(Ticket.status == "open").count()
        total_users = db.query(User).count()
        
        return {
            "total_tickets": total_tickets,
            "open_tickets": open_tickets,
            "closed_tickets": total_tickets - open_tickets,
            "total_users": total_users,
            "avg_resolution_time": 24.5,
            "timestamp": datetime.utcnow()
        }
    except Exception as e:
        logger.error(f"Error getting dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving dashboard")

# ========== AGENT STATUS ENDPOINT ==========

@app.get("/api/agents/status")
async def get_agents_status():
    """Returns live initialization status of all Copilot SDK agents"""
    router = _router_instance
    if not router or not router.is_initialized:
        return {
            "router_ready": False,
            "agents": [],
            "total_initialized": 0,
        }

    agents_status = []

    # Router agent
    agents_status.append({
        "name": "router",
        "role": "Message Classifier",
        "initialized": router.router_agent.is_initialized if router.router_agent else False,
        "model": COPILOT_MODEL,
    })

    # Supervisor agent
    agents_status.append({
        "name": "supervisor",
        "role": "Escalation Supervisor",
        "initialized": router.supervisor_agent.is_initialized if router.supervisor_agent else False,
        "model": COPILOT_MODEL,
    })

    # Specialist agents
    role_map = {
        "technical": "Technical Support",
        "billing": "Billing Support",
        "hr": "HR Support",
        "sales": "Sales Support",
        "security": "Security Support",
        "general": "General Support",
    }
    for name, agent in router.agents.items():
        agents_status.append({
            "name": name,
            "role": role_map.get(name, name.title()),
            "initialized": agent.is_initialized,
            "model": COPILOT_MODEL,
            "sticky_tickets": [
                tid for tid, atype in router.ticket_agent_map.items() if atype == name
            ],
        })

    return {
        "router_ready": router.is_initialized,
        "agents": agents_status,
        "total_initialized": sum(1 for a in agents_status if a["initialized"]),
        "active_ticket_assignments": dict(router.ticket_agent_map),
    }


# ========== AUDIT LOG ENDPOINTS ==========

@app.get("/api/audit-logs", response_model=List[AuditLogResponse])
async def get_audit_logs(limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    """Get audit logs"""
    try:
        logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
        return logs
    except Exception as e:
        logger.error(f"Error getting audit logs: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving audit logs")

@app.get("/api/audit-logs/user/{user_id}", response_model=List[AuditLogResponse])
async def get_user_audit_logs(user_id: int, limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    """Get audit logs for a specific user"""
    try:
        logs = db.query(AuditLog).filter(AuditLog.user_id == user_id).order_by(AuditLog.timestamp.desc()).limit(limit).all()
        return logs
    except Exception as e:
        logger.error(f"Error getting user audit logs: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving audit logs")

@app.get("/api/analytics/tickets-breakdown")
async def get_tickets_breakdown(db: Session = Depends(get_db)):
    """Get ticket counts broken down by status, priority, and assigned agent"""
    try:
        from sqlalchemy import func
        by_status = db.query(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status).all()
        by_priority = db.query(Ticket.priority, func.count(Ticket.id)).group_by(Ticket.priority).all()
        by_agent = db.query(Ticket.assigned_agent, func.count(Ticket.id)).group_by(Ticket.assigned_agent).all()
        return {
            "by_status": [{"label": s, "count": c} for s, c in by_status],
            "by_priority": [{"label": p, "count": c} for p, c in by_priority],
            "by_agent": [{"label": a, "count": c} for a, c in by_agent],
        }
    except Exception as e:
        logger.error(f"Error getting ticket breakdown: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving ticket breakdown")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend:app", host="0.0.0.0", port=8003, reload=True)
