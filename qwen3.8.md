# new-project
Absolutely — you’re thinking in the right direction.

You’re not just building a “website + chatbot”.  
You’re building a **real-time AI voice calling platform**, so you need:

- Marketing frontend
- Admin panel
- Auth
- Campaign management
- Contact management
- Call control
- Telephony bridge (Vicidial / SIP / WebRTC / Twilio / FreeSWITCH)
- LLM engine
- Voice pipeline (STT → LLM → TTS)
- Call logs
- Live status
- Compliance / DNC / consent handling
- Observability
- Production hardening

I’ll give you a **complete modular starter kit** below.

---

# 1. What else you need beyond your list

Your list is good, but for a real cold-call AI platform, add these:

## A. Voice pipeline
If the model is text-based or persona-based, you still need:

- **STT**: speech-to-text
  - Deepgram
  - Whisper
  - Azure Speech
  - Google STT
- **LLM**: NVIDIA NIM / PersonFlex / similar
- **TTS**: text-to-speech
  - ElevenLabs
  - Cartesia
  - Azure TTS
  - NVIDIA / other realtime TTS

## B. Call orchestration
You need:

- greeting flow
- objection handling
- opt-out detection
- DNC detection
- human handoff
- call summary
- outcome classification
- retry / no-answer logic
- voicemail detection (AMD)

## C. Compliance
Cold calling is heavily regulated.

You should add:

- consent tracking
- DNC list
- opt-out handling
- call recording disclosure
- AI disclosure
- timezone / calling-window rules
- TCPA / GDPR / CCPA awareness

I’ll include basic consent + DNC logic in the starter kit.

## D. Production needs
Later you should add:

- PostgreSQL instead of SQLite
- Redis + Celery / RQ for background jobs
- Webhook ingestion from telephony provider
- Sentry / logging / tracing
- rate limiting
- secrets manager
- Docker / Kubernetes
- websocket scaling
- audit logs
- analytics dashboard

---

# 2. Recommended architecture

## High-level flow

```text
Lead / Contact
     ↓
Dialer / Telephony Layer
(Vicidial / SIP / WebRTC / Twilio / FreeSWITCH)
     ↓
Voice Bridge
(audio in / audio out)
     ↓
STT
     ↓
Conversation Manager
     ↓
LLM (NVIDIA NIM / PersonFlex)
     ↓
TTS
     ↓
Back to caller
```

## Platform components

```text
Frontend
- Landing page
- Admin login
- Campaign dashboard
- Live call monitor
- Logs / health

Backend
- FastAPI
- Auth
- Campaign APIs
- Contact APIs
- Call APIs
- Webhook APIs
- WebSocket voice bridge
- LLM client
- Telephony adapter

Data
- Users
- Campaigns
- Contacts
- Calls
- Call messages/transcripts
- Logs
```

---

# 3. Project structure

Use this structure:

```bash
coldcall-ai/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── campaigns.py
│   │   │   ├── calls.py
│   │   │   ├── health.py
│   │   │   ├── logs.py
│   │   │   ├── telephony.py
│   │   │   └── voice_ws.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── llm_nvidia.py
│   │       ├── orchestrator.py
│   │       ├── prompting.py
│   │       ├── utils.py
│   │       └── telephony/
│   │           ├── __init__.py
│   │           └── vicidial.py
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── .env.example
│   └── src/
│       ├── main.jsx
│       ├── index.css
│       ├── App.jsx
│       ├── lib/
│       │   └── api.js
│       └── pages/
│           ├── Landing.jsx
│           ├── AdminLogin.jsx
│           └── AdminDashboard.jsx
└── docker-compose.yml
```

---

# 4. Backend code

---

## `backend/requirements.txt`

```txt
fastapi
uvicorn[standard]
sqlalchemy
pydantic
pydantic-settings
python-jose[cryptography]
passlib[bcrypt]
bcrypt==4.0.1
python-multipart
httpx
websockets
email-validator
```

---

## `backend/.env.example`

```env
DATABASE_URL=sqlite:///./coldcall.db

JWT_SECRET=change-me-now
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=admin123

NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_API_KEY=
NVIDIA_MODEL=nvidia/personaflex-7b

VICIDIAL_BASE_URL=
VICIDIAL_USER=
VICIDIAL_PASS=

WEB_PUBLIC_URL=http://localhost:8000
REQUIRE_CONSENT=true
```

---

## `backend/Dockerfile`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## `backend/app/config.py`

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ColdCall AI Platform"

    database_url: str = "sqlite:///./coldcall.db"

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    admin_email: str = "admin@example.com"
    admin_password: str = "admin123"

    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_api_key: str = ""
    nvidia_model: str = "nvidia/personaflex-7b"
    max_tokens: int = 350
    temperature: float = 0.7

    vicidial_base_url: str = ""
    vicidial_user: str = ""
    vicidial_pass: str = ""

    web_public_url: str = "http://localhost:8000"
    require_consent: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
```

---

## `backend/app/database.py`

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

---

## `backend/app/models.py`

```python
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    JSON,
)
from sqlalchemy.orm import relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    persona = Column(String(255), default="AI Sales Agent")
    objective = Column(Text, default="Qualify the prospect and book a meeting.")
    greeting = Column(Text, default="Hi, this is an AI assistant. Is now a quick minute?")
    compliance_message = Column(Text, default="This call may be recorded and may use AI.")
    created_at = Column(DateTime, default=datetime.utcnow)

    contacts = relationship("Contact", back_populates="campaign")
    calls = relationship("Call", back_populates="campaign")


class Contact(Base):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    name = Column(String(255), default="")
    phone = Column(String(64), nullable=False)
    consent = Column(Boolean, default=False)
    dnc = Column(Boolean, default=False)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    campaign = relationship("Campaign", back_populates="contacts")
    calls = relationship("Call", back_populates="contact")


class Call(Base):
    __tablename__ = "calls"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    contact_id = Column(Integer, ForeignKey("contacts.id"), nullable=False)
    direction = Column(String(20), default="outbound")
    status = Column(String(30), default="INITIATED")
    outcome = Column(String(50), nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)
    duration = Column(Integer, nullable=True)
    vicidial_call_id = Column(String(120), nullable=True)

    campaign = relationship("Campaign", back_populates="calls")
    contact = relationship("Contact", back_populates="calls")
    messages = relationship("CallMessage", back_populates="call")


class CallMessage(Base):
    __tablename__ = "call_messages"

    id = Column(Integer, primary_key=True, index=True)
    call_id = Column(Integer, ForeignKey("calls.id"), nullable=False)
    role = Column(String(20), nullable=False)  # user | assistant | system
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    call = relationship("Call", back_populates="messages")


class Log(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    level = Column(String(20), default="INFO")
    source = Column(String(80), default="app")
    message = Column(Text, nullable=False)
    meta = Column(JSON, default=dict)
```

---

## `backend/app/schemas.py`

```python
from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, ConfigDict


class UserCreate(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    is_admin: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CampaignCreate(BaseModel):
    name: str
    persona: Optional[str] = "AI Sales Agent"
    objective: Optional[str] = "Qualify the prospect and book a meeting."
    greeting: Optional[str] = "Hi, this is an AI assistant. Is now a quick minute?"
    compliance_message: Optional[str] = "This call may be recorded and may use AI."


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    persona: Optional[str] = None
    objective: Optional[str] = None
    greeting: Optional[str] = None
    compliance_message: Optional[str] = None


class CampaignOut(BaseModel):
    id: int
    name: str
    persona: Optional[str]
    objective: Optional[str]
    greeting: Optional[str]
    compliance_message: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ContactCreate(BaseModel):
    name: str
    phone: str
    consent: bool = False
    notes: Optional[str] = ""


class ContactOut(BaseModel):
    id: int
    campaign_id: int
    name: str
    phone: str
    consent: bool
    dnc: bool
    notes: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConsentBody(BaseModel):
    consent: bool


class DncBody(BaseModel):
    dnc: bool


class CallStart(BaseModel):
    campaign_id: int
    contact_id: int
    direction: str = "outbound"


class CallOut(BaseModel):
    id: int
    campaign_id: int
    contact_id: int
    direction: str
    status: str
    outcome: Optional[str]
    started_at: datetime
    ended_at: Optional[datetime]
    duration: Optional[int]
    vicidial_call_id: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class CallMessageOut(BaseModel):
    id: int
    call_id: int
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LogOut(BaseModel):
    id: int
    created_at: datetime
    level: str
    source: str
    message: str
    meta: Optional[Dict[str, Any]] = {}

    model_config = ConfigDict(from_attributes=True)


class HealthOut(BaseModel):
    status: str
    model: str
    latency_ms: Optional[int] = None
    details: Optional[str] = None
```

---

## `backend/app/security.py`

```python
from datetime import datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm]
        )
        email = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user
```

---

## `backend/app/services/utils.py`

```python
from sqlalchemy.orm import Session

from app.models import Log


def add_log(
    db: Session,
    level: str,
    source: str,
    message: str,
    meta: dict | None = None
):
    db.add(
        Log(
            level=level,
            source=source,
            message=message,
            meta=meta or {}
        )
    )
    db.flush()
```

---

## `backend/app/services/prompting.py`

```python
from typing import List

from app.models import Campaign, Contact, CallMessage


def build_system_prompt(campaign: Campaign, contact: Contact) -> str:
    return f"""
You are {campaign.persona or 'an AI voice agent'} calling {contact.name or 'a prospect'} for campaign: {campaign.name}.

Objective:
{campaign.objective or 'Qualify the prospect and book a meeting.'}

Greeting:
{campaign.greeting or 'Hi, this is an AI assistant. Is now a quick minute?'}

Compliance:
{campaign.compliance_message or 'This call may be recorded and may use AI.'}

Rules:
- Keep responses under 2 sentences and conversational.
- Ask one question at a time.
- Never claim to be human. If asked, disclose that you are an AI.
- Do not invent pricing, legal terms, medical advice, or capabilities.
- If user says stop, do not call, remove me, or unsubscribe, acknowledge and end the call.
- If user is angry, apologize and offer to end the call.
- If user asks for a human, say you can arrange a human callback if allowed.
""".strip()


def build_messages(
    campaign: Campaign,
    contact: Contact,
    history: List[CallMessage]
):
    messages = [
        {
            "role": "system",
            "content": build_system_prompt(campaign, contact)
        }
    ]

    for msg in history[-20:]:
        messages.append(
            {
                "role": msg.role,
                "content": msg.content
            }
        )

    return messages
```

---

## `backend/app/services/llm_nvidia.py`

```python
import time
from typing import List, Dict, Any, Optional

import httpx

from app.config import settings


def fallback_response(messages: List[Dict[str, str]]) -> str:
    last_user = ""
    for msg in reversed(messages):
        if msg.get("role") == "user":
            last_user = msg.get("content", "").lower()
            break

    if any(word in last_user for word in ["hello", "hi", "hey"]):
        return "Hi, this is an AI assistant. Is now a quick minute?"

    if "price" in last_user:
        return "I can help with pricing. Could you tell me what use case you're interested in?"

    if "not interested" in last_user:
        return "Understood. Just so I don't waste your time, should I close this out for now?"

    return "Thanks for sharing. Could you tell me a little more about your current outbound calling process?"


async def chat_completion(
    messages: List[Dict[str, str]],
    model: Optional[str] = None
) -> str:
    headers = {
        "Authorization": f"Bearer {settings.nvidia_api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model or settings.nvidia_model,
        "messages": messages,
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
        "stream": False
    }

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            f"{settings.nvidia_base_url.rstrip('/')}/chat/completions",
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()


async def generate_response(
    messages: List[Dict[str, str]],
    model: Optional[str] = None
) -> str:
    if not settings.nvidia_api_key:
        return fallback_response(messages)

    try:
        return await chat_completion(messages, model)
    except Exception:
        return fallback_response(messages)


async def check_model_health() -> Dict[str, Any]:
    start = time.time()

    if not settings.nvidia_api_key:
        return {
            "status": "unconfigured",
            "model": settings.nvidia_model,
            "latency_ms": 0,
            "details": "Set NVIDIA_API_KEY to enable real model calls."
        }

    try:
        await chat_completion([{"role": "user", "content": "ping"}])
        latency = int((time.time() - start) * 1000)
        return {
            "status": "ok",
            "model": settings.nvidia_model,
            "latency_ms": latency,
            "details": "Model responded successfully."
        }
    except httpx.HTTPStatusError as e:
        latency = int((time.time() - start) * 1000)
        return {
            "status": "error",
            "model": settings.nvidia_model,
            "latency_ms": latency,
            "details": f"HTTP {e.response.status_code}: {e.response.text[:200]}"
        }
    except Exception as e:
        latency = int((time.time() - start) * 1000)
        return {
            "status": "error",
            "model": settings.nvidia_model,
            "latency_ms": latency,
            "details": str(e)
        }
```

---

## `backend/app/services/orchestrator.py`

```python
from sqlalchemy.orm import Session

from app.models import Call, Contact, Campaign, CallMessage
from app.services.llm_nvidia import generate_response
from app.services.prompting import build_messages
from app.services.utils import add_log

STOP_PHRASES = [
    "stop",
    "do not call",
    "dont call",
    "don't call",
    "remove me",
    "unsubscribe",
    "take me off",
    "never call me",
]


def is_opt_out(text: str) -> bool:
    lowered = text.lower()
    return any(phrase in lowered for phrase in STOP_PHRASES)


async def handle_user_text(
    db: Session,
    call_id: int,
    text: str
):
    call = db.query(Call).filter(Call.id == call_id).first()
    if not call:
        raise ValueError("Call not found")

    contact = db.query(Contact).filter(Contact.id == call.contact_id).first()
    campaign = db.query(Campaign).filter(Campaign.id == call.campaign_id).first()

    if call.status in ["ENDED", "FAILED", "ERROR"]:
        return "This call has already ended.", True

    if call.status == "INITIATED":
        call.status = "LIVE"

    db.add(
        CallMessage(
            call_id=call.id,
            role="user",
            content=text
        )
    )
    db.flush()

    if is_opt_out(text):
        contact.dnc = True
        call.outcome = "DNC"
        call.status = "ENDED"

        reply = "Understood. I will remove this number from our calling list. Have a good day."
        db.add(
            CallMessage(
                call_id=call.id,
                role="assistant",
                content=reply
            )
        )
        add_log(
            db,
            "INFO",
            "orchestrator",
            "Opt-out detected during call",
            {"call_id": call.id}
        )
        db.commit()
        return reply, True

    history = (
        db.query(CallMessage)
        .filter(CallMessage.call_id == call.id)
        .order_by(CallMessage.id.asc())
        .all()
    )

    messages = build_messages(campaign, contact, history)
    reply = await generate_response(messages)

    db.add(
        CallMessage(
            call_id=call.id,
            role="assistant",
            content=reply
        )
    )

    add_log(
        db,
        "INFO",
        "orchestrator",
        "Generated assistant reply",
        {"call_id": call.id}
    )

    db.commit()
    return reply, False
```

---

## `backend/app/services/telephony/vicidial.py`

```python
import uuid

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Call, Campaign, Contact
from app.services.utils import add_log


async def place_outbound_call(
    db: Session,
    call: Call,
    campaign: Campaign,
    contact: Contact
):
    """
    Placeholder Vicidial bridge.

    In production, this should call your Vicidial API / Asterisk bridge / media gateway.
    The exact endpoint depends on how you integrate Vicidial:
      - Vicidial non-agent API
      - Asterisk ARI
      - SIP trunk bridge
      - external webhook dialer
    """

    if not settings.vicidial_base_url:
        call.status = "SIMULATED"
        call.vicidial_call_id = f"SIM-{uuid.uuid4().hex[:12]}"
        add_log(
            db,
            "WARNING",
            "telephony",
            "Vicidial not configured. Simulated call created.",
            {"call_id": call.id}
        )
        db.commit()
        return {
            "simulated": True,
            "call_id": call.id,
            "vicidial_call_id": call.vicidial_call_id
        }

    payload = {
        "source": "coldcall_ai",
        "user": settings.vicidial_user,
        "pass": settings.vicidial_pass,
        "function": "place_call",
        "phone_number": contact.phone,
        "campaign_id": campaign.name,
        "lead_id": contact.id,
        "call_id": call.id,
        "web_callback_url": f"{settings.web_public_url}/api/telephony/vicidial/events",
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            # IMPORTANT:
            # Change this URL to your real Vicidial / bridge endpoint.
            response = await client.post(
                f"{settings.vicidial_base_url.rstrip('/')}/api/call",
                json=payload
            )
            response.raise_for_status()

            try:
                data = response.json()
            except Exception:
                data = {}

            call.vicidial_call_id = str(
                data.get("call_id")
                or data.get("vicidial_call_id")
                or uuid.uuid4().hex
            )
            call.status = "INITIATED"

            add_log(
                db,
                "INFO",
                "telephony",
                "Vicidial call request accepted",
                {
                    "call_id": call.id,
                    "response": data
                }
            )
            db.commit()

            return data

    except Exception as exc:
        call.status = "ERROR"
        call.outcome = "ERROR"
        add_log(
            db,
            "ERROR",
            "telephony",
            f"Vicidial call failed: {exc}",
            {"call_id": call.id}
        )
        db.commit()
        raise
```

---

## `backend/app/routers/auth.py`

```python
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import UserCreate, UserOut, Token
from app.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserOut)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    # For demo: only allow first user to register.
    # In production, remove this or protect it properly.
    existing_count = db.query(User).count()
    if existing_count > 0:
        raise HTTPException(
            status_code=403,
            detail="Registration disabled. Use the seeded admin user."
        )

    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        is_admin=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == form_data.username).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token({"sub": user.email})
    return {"access_token": token}
```

---

## `backend/app/routers/campaigns.py`

```python
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Campaign, Contact
from app.schemas import (
    CampaignCreate,
    CampaignUpdate,
    CampaignOut,
    ContactCreate,
    ContactOut,
    ConsentBody,
    DncBody,
)
from app.security import require_admin

router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])


@router.post("", response_model=CampaignOut)
def create_campaign(
    payload: CampaignCreate,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = Campaign(**payload.model_dump(exclude_unset=True))
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@router.get("", response_model=List[CampaignOut])
def list_campaigns(
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    return db.query(Campaign).order_by(Campaign.id.desc()).all()


@router.get("/{campaign_id}", response_model=CampaignOut)
def get_campaign(
    campaign_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@router.put("/{campaign_id}", response_model=CampaignOut)
def update_campaign(
    campaign_id: int,
    payload: CampaignUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(campaign, key, value)

    db.commit()
    db.refresh(campaign)
    return campaign


@router.post("/{campaign_id}/contacts", response_model=ContactOut)
def add_contact(
    campaign_id: int,
    payload: ContactCreate,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    contact = Contact(
        campaign_id=campaign_id,
        **payload.model_dump(exclude_unset=True)
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


@router.get("/{campaign_id}/contacts", response_model=List[ContactOut])
def list_contacts(
    campaign_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    return (
        db.query(Contact)
        .filter(Contact.campaign_id == campaign_id)
        .order_by(Contact.id.desc())
        .all()
    )


@router.post("/{campaign_id}/contacts/{contact_id}/consent", response_model=ContactOut)
def set_consent(
    campaign_id: int,
    contact_id: int,
    payload: ConsentBody,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    contact = (
        db.query(Contact)
        .filter(Contact.id == contact_id, Contact.campaign_id == campaign_id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    contact.consent = payload.consent
    db.commit()
    db.refresh(contact)
    return contact


@router.post("/{campaign_id}/contacts/{contact_id}/dnc", response_model=ContactOut)
def set_dnc(
    campaign_id: int,
    contact_id: int,
    payload: DncBody,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    contact = (
        db.query(Contact)
        .filter(Contact.id == contact_id, Contact.campaign_id == campaign_id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    contact.dnc = payload.dnc
    db.commit()
    db.refresh(contact)
    return contact
```

---

## `backend/app/routers/calls.py`

```python
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Campaign, Contact, Call, CallMessage
from app.schemas import CallStart, CallOut, CallMessageOut
from app.security import require_admin
from app.services.telephony.vicidial import place_outbound_call

router = APIRouter(prefix="/api/calls", tags=["calls"])


@router.post("/start", response_model=CallOut)
async def start_call(
    payload: CallStart,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = db.query(Campaign).filter(Campaign.id == payload.campaign_id).first()
    contact = db.query(Contact).filter(Contact.id == payload.contact_id).first()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    if contact.dnc:
        raise HTTPException(status_code=400, detail="Contact is on DNC list")

    if settings.require_consent and not contact.consent:
        raise HTTPException(
            status_code=400,
            detail="Contact does not have consent for outbound calls"
        )

    call = Call(
        campaign_id=campaign.id,
        contact_id=contact.id,
        direction=payload.direction,
        status="INITIATED",
        started_at=datetime.utcnow()
    )
    db.add(call)
    db.flush()

    try:
        await place_outbound_call(db, call, campaign, contact)
    except Exception:
        raise HTTPException(status_code=502, detail="Telephony provider call failed")

    db.refresh(call)
    return call


@router.get("", response_model=List[CallOut])
def list_calls(
    limit: int = 100,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    return db.query(Call).order_by(Call.id.desc()).limit(limit).all()


@router.get("/live", response_model=List[CallOut])
def live_calls(
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    statuses = ["INITIATED", "RINGING", "CONNECTED", "LIVE", "SIMULATED"]
    return (
        db.query(Call)
        .filter(Call.status.in_(statuses))
        .order_by(Call.id.desc())
        .all()
    )


@router.get("/{call_id}/messages", response_model=List[CallMessageOut])
def call_messages(
    call_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    return (
        db.query(CallMessage)
        .filter(CallMessage.call_id == call_id)
        .order_by(CallMessage.id.asc())
        .all()
    )
```

---

## `backend/app/routers/health.py`

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import HealthOut
from app.security import get_current_user
from app.services.llm_nvidia import check_model_health

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("", response_model=HealthOut)
async def health(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return await check_model_health()
```

---

## `backend/app/routers/logs.py`

```python
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Log
from app.schemas import LogOut
from app.security import require_admin

router = APIRouter(prefix="/api/logs", tags=["logs"])


@router.get("", response_model=List[LogOut])
def logs(
    limit: int = 200,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    return db.query(Log).order_by(Log.id.desc()).limit(limit).all()
```

---

## `backend/app/routers/telephony.py`

```python
from datetime import datetime
from typing import Optional, Dict, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Call
from app.services.utils import add_log

router = APIRouter(prefix="/api/telephony", tags=["telephony"])


class VicidialEvent(BaseModel):
    event: Optional[str] = None
    call_id: Optional[int] = None
    vicidial_call_id: Optional[str] = None
    status: Optional[str] = None
    outcome: Optional[str] = None
    duration: Optional[int] = None
    data: Optional[Dict[str, Any]] = None


@router.post("/vicidial/events")
async def vicidial_events(
    payload: VicidialEvent,
    db: Session = Depends(get_db)
):
    call = None

    if payload.call_id:
        call = db.query(Call).filter(Call.id == payload.call_id).first()
    elif payload.vicidial_call_id:
        call = (
            db.query(Call)
            .filter(Call.vicidial_call_id == payload.vicidial_call_id)
            .first()
        )

    if not call:
        add_log(
            db,
            "WARNING",
            "telephony",
            "Event received for unknown call",
            payload.model_dump()
        )
        db.commit()
        return {"ok": False, "detail": "Unknown call"}

    if payload.status:
        call.status = payload.status

    if payload.outcome:
        call.outcome = payload.outcome

    if payload.duration is not None:
        call.duration = payload.duration

    if payload.event in ["call_ended", "hangup", "completed"] or payload.status in [
        "ENDED",
        "COMPLETED",
        "FAILED",
        "ERROR"
    ]:
        call.status = "ENDED"
        call.ended_at = datetime.utcnow()

    add_log(
        db,
        "INFO",
        "telephony",
        f"Vicidial event received: {payload.event or payload.status}",
        {"call_id": call.id}
    )

    db.commit()
    return {"ok": True, "call_id": call.id}
```

---

## `backend/app/routers/voice_ws.py`

```python
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Call
from app.services.orchestrator import handle_user_text

router = APIRouter()


@router.websocket("/ws/voice/{call_id}")
async def voice_ws(websocket: WebSocket, call_id: int):
    await websocket.accept()
    db: Session = SessionLocal()

    try:
        call = db.query(Call).filter(Call.id == call_id).first()

        if not call:
            await websocket.send_json({
                "type": "error",
                "message": "Call not found"
            })
            await websocket.close()
            return

        if call.status in ["ENDED", "FAILED", "ERROR"]:
            await websocket.send_json({
                "type": "error",
                "message": "Call already ended"
            })
            await websocket.close()
            return

        if call.status == "INITIATED":
            call.status = "LIVE"
            db.commit()

        await websocket.send_json({
            "type": "status",
            "message": "connected",
            "call_id": call_id
        })

        while True:
            data = await websocket.receive_json()
            event = data.get("event")

            if event == "user_transcript":
                text = str(data.get("text", "")).strip()
                if not text:
                    continue

                reply, ended = await handle_user_text(db, call_id, text)

                await websocket.send_json({
                    "type": "assistant_reply",
                    "text": reply,
                    "tts": {
                        "provider": "placeholder",
                        "text": reply
                    }
                })

                if ended:
                    await websocket.send_json({
                        "type": "call_ended",
                        "reason": "opt_out"
                    })
                    break

            elif event == "hangup":
                call = db.query(Call).filter(Call.id == call_id).first()
                call.status = "ENDED"
                call.outcome = "HANGUP"
                call.ended_at = datetime.utcnow()
                db.commit()

                await websocket.send_json({
                    "type": "call_ended",
                    "reason": "hangup"
                })
                break

            elif event == "audio":
                await websocket.send_json({
                    "type": "error",
                    "message": "Audio pipeline not configured. Send event=user_transcript for demo."
                })

            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown event: {event}"
                })

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        try:
            await websocket.send_json({
                "type": "error",
                "message": str(exc)
            })
        except Exception:
            pass
    finally:
        db.close()
```

---

## `backend/app/main.py`

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine, SessionLocal
from app.models import User, Campaign, Contact
from app.security import hash_password

from app.routers import (
    auth,
    campaigns,
    calls,
    health,
    logs,
    telephony,
    voice_ws,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # Seed admin user
        existing_user = db.query(User).first()
        if not existing_user:
            admin = User(
                email=settings.admin_email,
                hashed_password=hash_password(settings.admin_password),
                is_admin=True
            )
            db.add(admin)
            db.commit()

        # Seed sample campaign/contact
        existing_campaign = db.query(Campaign).first()
        if not existing_campaign:
            campaign = Campaign(
                name="Demo AI SDR",
                persona="Alex",
                objective="Book a 15-minute demo for an AI cold calling platform.",
                greeting="Hi, this is Alex, an AI assistant. Is now a quick minute?",
                compliance_message="This call may be recorded and may use AI."
            )
            db.add(campaign)
            db.flush()

            contact = Contact(
                campaign_id=campaign.id,
                name="Demo Prospect",
                phone="+15551234567",
                consent=True,
                notes="Sample seeded contact"
            )
            db.add(contact)
            db.commit()
    finally:
        db.close()

    yield


app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(campaigns.router)
app.include_router(calls.router)
app.include_router(health.router)
app.include_router(logs.router)
app.include_router(telephony.router)
app.include_router(voice_ws.router)


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "status": "ok",
        "docs": "/docs"
    }
```

---

# 5. Frontend code

---

## `frontend/package.json`

```json
{
  "name": "coldcall-ai-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "framer-motion": "^11.0.0",
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.22.0"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.2.1",
    "autoprefixer": "^10.4.17",
    "postcss": "^8.4.35",
    "tailwindcss": "^3.4.1",
    "vite": "^5.1.0"
  }
}
```

---

## `frontend/.env.example`

```env
VITE_API_URL=http://localhost:8000/api
VITE_WS_URL=ws://localhost:8000
```

---

## `frontend/index.html`

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>ColdCall AI</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

---

## `frontend/vite.config.js`

```js
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000
  }
});
```

---

## `frontend/tailwind.config.js`

```js
/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}"
  ],
  theme: {
    extend: {}
  },
  plugins: []
};
```

---

## `frontend/postcss.config.js`

```js
export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {}
  }
};
```

---

## `frontend/src/index.css`

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

body {
  @apply antialiased;
}
```

---

## `frontend/src/main.jsx`

```jsx
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

---

## `frontend/src/App.jsx`

```jsx
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import Landing from "./pages/Landing.jsx";
import AdminLogin from "./pages/AdminLogin.jsx";
import AdminDashboard from "./pages/AdminDashboard.jsx";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/admin" element={<AdminLogin />} />
        <Route path="/admin/dashboard" element={<AdminDashboard />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
```

---

## `frontend/src/lib/api.js`

```js
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
const WS_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8000";

export function getToken() {
  return localStorage.getItem("token");
}

export function setToken(token) {
  localStorage.setItem("token", token);
}

export function clearToken() {
  localStorage.removeItem("token");
}

export async function apiFetch(path, { method = "GET", body, auth = true } = {}) {
  const headers = {};

  if (body) {
    headers["Content-Type"] = "application/json";
  }

  if (auth && getToken()) {
    headers["Authorization"] = `Bearer ${getToken()}`;
  }

  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined
  });

  if (res.status === 401) {
    clearToken();
  }

  if (!res.ok) {
    let detail = await res.text();
    try {
      const parsed = JSON.parse(detail);
      detail = parsed.detail || detail;
    } catch (e) {
      // ignore
    }
    throw new Error(detail || `Request failed with status ${res.status}`);
  }

  if (res.status === 204) {
    return null;
  }

  return res.json();
}

export async function login(username, password) {
  const body = new URLSearchParams({
    username,
    password
  });

  const res = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded"
    },
    body
  });

  if (!res.ok) {
    throw new Error("Login failed");
  }

  const data = await res.json();
  setToken(data.access_token);
  return data;
}

export async function register(email, password) {
  return apiFetch("/auth/register", {
    method: "POST",
    body: { email, password },
    auth: false
  });
}

export const api = {
  getCampaigns: () => apiFetch("/campaigns"),
  createCampaign: (data) => apiFetch("/campaigns", { method: "POST", body: data }),
  getContacts: (campaignId) => apiFetch(`/campaigns/${campaignId}/contacts`),
  addContact: (campaignId, data) =>
    apiFetch(`/campaigns/${campaignId}/contacts`, { method: "POST", body: data }),

  getCalls: () => apiFetch("/calls?limit=50"),
  getLiveCalls: () => apiFetch("/calls/live"),
  startCall: (data) => apiFetch("/calls/start", { method: "POST", body: data }),

  getLogs: () => apiFetch("/logs?limit=100"),
  getHealth: () => apiFetch("/health")
};

export function voiceWebSocket(callId) {
  return new WebSocket(`${WS_URL}/ws/voice/${callId}`);
}
```

---

## `frontend/src/pages/Landing.jsx`

```jsx
import { motion } from "framer-motion";
import { Link } from "react-router-dom";

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.6 }
};

const features = [
  {
    title: "AI Voice Agents",
    desc: "Deploy natural-sounding AI agents that handle cold calls, qualification, and follow-up."
  },
  {
    title: "Vicidial & SIP Ready",
    desc: "Bridge into your existing dialer stack with Vicidial, SIP, WebRTC, or custom telephony."
  },
  {
    title: "Real-Time Control",
    desc: "Monitor live calls, outcomes, transcripts, and model health from one admin dashboard."
  },
  {
    title: "Compliance Aware",
    desc: "Built with consent tracking, DNC flags, opt-out handling, and AI disclosure support."
  }
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-slate-950 text-white overflow-hidden">
      <div className="absolute inset-0 bg-gradient-to-br from-indigo-950/40 via-slate-950 to-cyan-950/30" />

      <div className="relative z-10 mx-auto max-w-6xl px-6 pt-20 pb-24">
        <motion.div {...fadeUp} className="text-center">
          <span className="inline-block px-4 py-1 rounded-full bg-white/10 text-cyan-300 text-sm font-medium mb-6">
            AI Cold Calling Platform
          </span>

          <h1 className="text-4xl md:text-6xl font-bold tracking-tight leading-tight">
            Launch AI Cold Calling Agents
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-300 to-indigo-300">
              {" "}in minutes
            </span>
          </h1>

          <p className="mt-6 text-lg text-slate-300 max-w-2xl mx-auto">
            Build, deploy, and manage real-time AI voice agents for outbound campaigns.
            Connect your dialer, monitor live calls, and scale conversations intelligently.
          </p>

          <div className="mt-10 flex flex-col sm:flex-row gap-4 justify-center">
            <Link
              to="/admin"
              className="px-8 py-4 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold transition"
            >
              Open Admin Panel
            </Link>

            <a
              href="http://localhost:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="px-8 py-4 rounded-xl border border-white/15 bg-white/5 hover:bg-white/10 font-semibold transition"
            >
              View API Docs
            </a>
          </div>
        </motion.div>

        <motion.div
          {...fadeUp}
          transition={{ delay: 0.15 }}
          className="mt-24 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6"
        >
          {features.map((feature, i) => (
            <motion.div
              key={feature.title}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: i * 0.08 }}
              viewport={{ once: true }}
              className="rounded-2xl border border-white/10 bg-white/5 p-6 shadow-lg"
            >
              <h3 className="text-lg font-semibold mb-3">{feature.title}</h3>
              <p className="text-sm text-slate-300">{feature.desc}</p>
            </motion.div>
          ))}
        </motion.div>

        <motion.div
          {...fadeUp}
          transition={{ delay: 0.25 }}
          className="mt-24 rounded-3xl border border-white/10 bg-gradient-to-r from-cyan-500/10 to-indigo-500/10 p-10 text-center"
        >
          <h2 className="text-3xl font-bold">Ready to automate outbound conversations?</h2>
          <p className="mt-4 text-slate-300">
            Start with a production-minded starter kit and expand into full telephony,
            analytics, and voice AI orchestration.
          </p>

          <Link
            to="/admin"
            className="mt-8 inline-block px-8 py-4 rounded-xl bg-white text-slate-950 font-semibold hover:bg-slate-200 transition"
          >
            Get Started
          </Link>
        </motion.div>
      </div>
    </div>
  );
}
```

---

## `frontend/src/pages/AdminLogin.jsx`

```jsx
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { login } from "../lib/api.js";

export default function AdminLogin() {
  const navigate = useNavigate();

  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("admin123");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      await login(email, password);
      navigate("/admin/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 text-white px-6">
      <div className="w-full max-w-md rounded-3xl border border-white/10 bg-white/5 p-8 shadow-xl">
        <h1 className="text-2xl font-bold mb-2">Admin Login</h1>
        <p className="text-sm text-slate-300 mb-8">
          Default seeded login: <span className="text-cyan-300">admin@example.com / admin123</span>
        </p>

        {error && (
          <div className="mb-4 rounded-lg bg-red-500/15 border border-red-400/30 text-red-300 px-4 py-3 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm text-slate-300 mb-1">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-xl bg-slate-900 border border-white/10 px-4 py-3 outline-none focus:border-cyan-400"
              required
            />
          </div>

          <div>
            <label className="block text-sm text-slate-300 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl bg-slate-900 border border-white/10 px-4 py-3 outline-none focus:border-cyan-400"
              required
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-3 transition disabled:opacity-60"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>
      </div>
    </div>
  );
}
```

---

## `frontend/src/pages/AdminDashboard.jsx`

```jsx
import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  api,
  clearToken,
  getToken,
  voiceWebSocket
} from "../lib/api.js";

export default function AdminDashboard() {
  const navigate = useNavigate();

  const [error, setError] = useState("");
  const [health, setHealth] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [selectedCampaign, setSelectedCampaign] = useState(null);
  const [contacts, setContacts] = useState([]);
  const [calls, setCalls] = useState([]);
  const [logs, setLogs] = useState([]);

  const [campaignForm, setCampaignForm] = useState({
    name: "",
    persona: "AI SDR",
    objective: "Book a demo",
    greeting: "Hi, this is an AI assistant. Is now a quick minute?",
    compliance_message: "This call may be recorded and may use AI."
  });

  const [contactForm, setContactForm] = useState({
    name: "",
    phone: "",
    consent: true,
    notes: ""
  });

  const [activeCallId, setActiveCallId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [userText, setUserText] = useState("");

  const wsRef = useRef(null);

  const loadCoreData = useCallback(async () => {
    try {
      const [healthData, campaignData, callData, logData] = await Promise.all([
        api.getHealth(),
        api.getCampaigns(),
        api.getCalls(),
        api.getLogs()
      ]);

      setHealth(healthData);
      setCampaigns(campaignData);
      setCalls(callData);
      setLogs(logData);

      if (!selectedCampaign && campaignData.length > 0) {
        setSelectedCampaign(campaignData[0]);
      }
    } catch (err) {
      setError(err.message);
    }
  }, [selectedCampaign]);

  useEffect(() => {
    if (!getToken()) {
      navigate("/admin");
      return;
    }

    loadCoreData();
    const interval = setInterval(loadCoreData, 5000);

    return () => clearInterval(interval);
  }, [loadCoreData, navigate]);

  useEffect(() => {
    if (!selectedCampaign) return;

    api
      .getContacts(selectedCampaign.id)
      .then(setContacts)
      .catch((err) => setError(err.message));
  }, [selectedCampaign]);

  function logout() {
    clearToken();
    navigate("/admin");
  }

  async function createCampaign(e) {
    e.preventDefault();
    setError("");

    try {
      await api.createCampaign(campaignForm);
      setCampaignForm((prev) => ({ ...prev, name: "" }));
      await loadCoreData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function addContact(e) {
    e.preventDefault();
    setError("");

    if (!selectedCampaign) return;

    try {
      await api.addContact(selectedCampaign.id, contactForm);
      setContactForm({
        name: "",
        phone: "",
        consent: true,
        notes: ""
      });

      const updatedContacts = await api.getContacts(selectedCampaign.id);
      setContacts(updatedContacts);
    } catch (err) {
      setError(err.message);
    }
  }

  function connectWebSocket(callId) {
    if (wsRef.current) {
      wsRef.current.close();
    }

    const ws = voiceWebSocket(callId);
    wsRef.current = ws;

    ws.onopen = () => {
      setMessages((prev) => [
        ...prev,
        { role: "system", content: `WebSocket connected for call ${callId}` }
      ]);
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);

      if (data.type === "assistant_reply") {
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: data.text }
        ]);
      } else {
        setMessages((prev) => [
          ...prev,
          { role: "system", content: JSON.stringify(data) }
        ]);
      }
    };

    ws.onclose = () => {
      setMessages((prev) => [
        ...prev,
        { role: "system", content: "WebSocket closed" }
      ]);
    };

    ws.onerror = () => {
      setMessages((prev) => [
        ...prev,
        { role: "system", content: "WebSocket error" }
      ]);
    };
  }

  async function startCall(contact) {
    setError("");

    try {
      const call = await api.startCall({
        campaign_id: selectedCampaign.id,
        contact_id: contact.id,
        direction: "outbound"
      });

      setActiveCallId(call.id);
      setMessages([
        {
          role: "system",
          content: `Call ${call.id} started. Status: ${call.status}`
        }
      ]);

      connectWebSocket(call.id);
      await loadCoreData();
    } catch (err) {
      setError(err.message);
    }
  }

  function sendTranscript(e) {
    e.preventDefault();

    if (!wsRef.current || !userText.trim()) return;

    const text = userText.trim();

    setMessages((prev) => [
      ...prev,
      { role: "user", content: text }
    ]);

    wsRef.current.send(
      JSON.stringify({
        event: "user_transcript",
        text
      })
    );

    setUserText("");
  }

  return (
    <div className="min-h-screen bg-slate-950 text-white">
      <div className="mx-auto max-w-7xl px-6 py-8">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold">Admin Dashboard</h1>
            <p className="text-slate-300 mt-1">
              Manage campaigns, contacts, live calls, and model health
            </p>
          </div>

          <button
            onClick={logout}
            className="rounded-xl border border-white/15 bg-white/5 px-5 py-3 hover:bg-white/10 transition"
          >
            Logout
          </button>
        </div>

        {error && (
          <div className="mb-6 rounded-xl border border-red-400/30 bg-red-500/15 px-4 py-3 text-red-300">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          {/* Left column */}
          <div className="space-y-6">
            <div className="rounded-3xl border border-white/10 bg-white/5 p-6">
              <h2 className="text-xl font-semibold mb-4">Model Health</h2>

              {health ? (
                <div className="space-y-2 text-sm">
                  <div>
                    <span className="text-slate-300">Status: </span>
                    <span
                      className={
                        health.status === "ok"
                          ? "text-emerald-300 font-semibold"
                          : health.status === "unconfigured"
                          ? "text-yellow-300 font-semibold"
                          : "text-red-300 font-semibold"
                      }
                    >
                      {health.status}
                    </span>
                  </div>

                  <div>
                    <span className="text-slate-300">Model: </span>
                    <span className="text-white">{health.model}</span>
                  </div>

                  <div>
                    <span className="text-slate-300">Latency: </span>
                    <span className="text-white">{health.latency_ms} ms</span>
                  </div>

                  {health.details && (
                    <div className="text-slate-300 mt-2">{health.details}</div>
                  )}
                </div>
              ) : (
                <p className="text-slate-300">Loading health...</p>
              )}
            </div>

            <div className="rounded-3xl border border-white/10 bg-white/5 p-6">
              <h2 className="text-xl font-semibold mb-4">Create Campaign</h2>

              <form onSubmit={createCampaign} className="space-y-3">
                <input
                  type="text"
                  placeholder="Campaign name"
                  value={campaignForm.name}
                  onChange={(e) =>
                    setCampaignForm((prev) => ({ ...prev, name: e.target.value }))
                  }
                  className="w-full rounded-xl bg-slate-900 border border-white/10 px-4 py-3 outline-none focus:border-cyan-400"
                  required
                />

                <input
                  type="text"
                  placeholder="Persona"
                  value={campaignForm.persona}
                  onChange={(e) =>
                    setCampaignForm((prev) => ({ ...prev, persona: e.target.value }))
                  }
                  className="w-full rounded-xl bg-slate-900 border border-white/10 px-4 py-3 outline-none focus:border-cyan-400"
                />

                <textarea
                  placeholder="Objective"
                  value={campaignForm.objective}
                  onChange={(e) =>
                    setCampaignForm((prev) => ({ ...prev, objective: e.target.value }))
                  }
                  className="w-full rounded-xl bg-slate-900 border border-white/10 px-4 py-3 outline-none focus:border-cyan-400 min-h-[80px]"
                />

                <textarea
                  placeholder="Greeting"
                  value={campaignForm.greeting}
                  onChange={(e) =>
                    setCampaignForm((prev) => ({ ...prev, greeting: e.target.value }))
                  }
                  className="w-full rounded-xl bg-slate-900 border border-white/10 px-4 py-3 outline-none focus:border-cyan-400 min-h-[80px]"
                />

                <button
                  type="submit"
                  className="w-full rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-3 transition"
                >
                  Create Campaign
                </button>
              </form>
            </div>

            <div className="rounded-3xl border border-white/10 bg-white/5 p-6">
              <h2 className="text-xl font-semibold mb-4">Campaigns</h2>

              <div className="space-y-3">
                {campaigns.map((campaign) => (
                  <button
                    key={campaign.id}
                    onClick={() => setSelectedCampaign(campaign)}
                    className={`w-full text-left rounded-xl px-4 py-3 border transition ${
                      selectedCampaign?.id === campaign.id
                        ? "border-cyan-400 bg-cyan-500/10"
                        : "border-white/10 bg-slate-900 hover:bg-white/5"
                    }`}
                  >
                    <div className="font-semibold">{campaign.name}</div>
                    <div className="text-sm text-slate-300 mt-1">
                      {campaign.persona}
                    </div>
                  </button>
                ))}

                {campaigns.length === 0 && (
                  <p className="text-slate-300 text-sm">No campaigns yet.</p>
                )}
              </div>
            </div>

            <div className="rounded-3xl border border-white/10 bg-white/5 p-6">
              <h2 className="text-xl font-semibold mb-4">Add Contact</h2>

              <form onSubmit={addContact} className="space-y-3">
                <input
                  type="text"
                  placeholder="Contact name"
                  value={contactForm.name}
                  onChange={(e) =>
                    setContactForm((prev) => ({ ...prev, name: e.target.value }))
                  }
                  className="w-full rounded-xl bg-slate-900 border border-white/10 px-4 py-3 outline-none focus:border-cyan-400"
                  required
                />

                <input
                  type="text"
                  placeholder="+15551234567"
                  value={contactForm.phone}
                  onChange={(e) =>
                    setContactForm((prev) => ({ ...prev, phone: e.target.value }))
                  }
                  className="w-full rounded-xl bg-slate-900 border border-white/10 px-4 py-3 outline-none focus:border-cyan-400"
                  required
                />

                <label className="flex items-center gap-2 text-sm text-slate-300">
                  <input
                    type="checkbox"
                    checked={contactForm.consent}
                    onChange={(e) =>
                      setContactForm((prev) => ({
                        ...prev,
                        consent: e.target.checked
                      }))
                    }
                  />
                  Contact has consent
                </label>

                <button
                  type="submit"
                  className="w-full rounded-xl bg-indigo-500 hover:bg-indigo-400 text-white font-semibold py-3 transition"
                >
                  Add Contact
                </button>
              </form>
            </div>
          </div>

          {/* Middle column */}
          <div className="space-y-6">
            <div className="rounded-3xl border border-white/10 bg-white/5 p-6">
              <h2 className="text-xl font-semibold mb-4">
                Contacts {selectedCampaign ? `- ${selectedCampaign.name}` : ""}
              </h2>

              <div className="space-y-3">
                {contacts.map((contact) => (
                  <div
                    key={contact.id}
                    className="rounded-xl border border-white/10 bg-slate-900 p-4"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <div className="font-semibold">{contact.name}</div>
                        <div className="text-sm text-slate-300">{contact.phone}</div>
                        <div className="text-xs text-slate-400 mt-1">
                          Consent: {contact.consent ? "Yes" : "No"} | DNC:{" "}
                          {contact.dnc ? "Yes" : "No"}
                        </div>
                      </div>

                      <button
                        onClick={() => startCall(contact)}
                        className="rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 px-4 py-2 text-sm font-semibold transition"
                      >
                        Start Call
                      </button>
                    </div>
                  </div>
                ))}

                {contacts.length === 0 && (
                  <p className="text-slate-300 text-sm">No contacts yet.</p>
                )}
              </div>
            </div>

            <div className="rounded-3xl border border-white/10 bg-white/5 p-6">
              <h2 className="text-xl font-semibold mb-4">Live Call Tester</h2>

              {!activeCallId ? (
                <p className="text-slate-300 text-sm">
                  Start a call to open the live conversation tester.
                </p>
              ) : (
                <div>
                  <div className="rounded-xl bg-slate-900 border border-white/10 p-4 h-72 overflow-y-auto space-y-3 mb-4">
                    {messages.map((msg, idx) => (
                      <div
                        key={idx}
                        className={`text-sm rounded-lg px-3 py-2 w-fit max-w-[85%] ${
                          msg.role === "user"
                            ? "bg-cyan-500/15 text-cyan-100 ml-auto"
                            : msg.role === "assistant"
                            ? "bg-indigo-500/15 text-indigo-100"
                            : "bg-white/10 text-slate-300"
                        }`}
                      >
                        <span className="block text-[11px] uppercase opacity-70 mb-1">
                          {msg.role}
                        </span>
                        {msg.content}
                      </div>
                    ))}
                  </div>

                  <form onSubmit={sendTranscript} className="flex gap-2">
                    <input
                      type="text"
                      value={userText}
                      onChange={(e) => setUserText(e.target.value)}
                      placeholder="Type user transcript..."
                      className="flex-1 rounded-xl bg-slate-900 border border-white/10 px-4 py-3 outline-none focus:border-cyan-400"
                    />

                    <button
                      type="submit"
                      className="rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold px-4 py-3 transition"
                    >
                      Send
                    </button>
                  </form>
                </div>
              )}
            </div>
          </div>

          {/* Right column */}
          <div className="space-y-6">
            <div className="rounded-3xl border border-white/10 bg-white/5 p-6">
              <h2 className="text-xl font-semibold mb-4">Calls</h2>

              <div className="space-y-3 max-h-[320px] overflow-y-auto pr-1">
                {calls.map((call) => (
                  <div
                    key={call.id}
                    className="rounded-xl border border-white/10 bg-slate-900 p-4"
                  >
                    <div className="flex items-center justify-between">
                      <div className="font-semibold">Call #{call.id}</div>
                      <span className="text-xs px-2 py-1 rounded-full bg-white/10">
                        {call.status}
                      </span>
                    </div>

                    <div className="text-sm text-slate-300 mt-2">
                      Outcome: {call.outcome || "-"}
                    </div>

                    <div className="text-xs text-slate-400 mt-1">
                      Started: {new Date(call.started_at).toLocaleString()}
                    </div>
                  </div>
                ))}

                {calls.length === 0 && (
                  <p className="text-slate-300 text-sm">No calls yet.</p>
                )}
              </div>
            </div>

            <div className="rounded-3xl border border-white/10 bg-white/5 p-6">
              <h2 className="text-xl font-semibold mb-4">Logs</h2>

              <div className="space-y-2 max-h-[360px] overflow-y-auto pr-1">
                {logs.map((log) => (
                  <div
                    key={log.id}
                    className="rounded-lg border border-white/10 bg-slate-900 px-3 py-2"
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-slate-400">
                        {new Date(log.created_at).toLocaleTimeString()}
                      </span>
                      <span className="text-cyan-300">{log.source}</span>
                    </div>
                    <div className="text-sm mt-1 text-slate-200">{log.message}</div>
                  </div>
                ))}

                {logs.length === 0 && (
                  <p className="text-slate-300 text-sm">No logs yet.</p>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
```

---

# 6. Docker Compose

## `docker-compose.yml`

```yaml
version: "3.9"

services:
  api:
    build: ./backend
    container_name: coldcall-api
    ports:
      - "8000:8000"
    env_file:
      - ./backend/.env
    volumes:
      - ./backend:/app

  frontend:
    image: node:20-alpine
    container_name: coldcall-frontend
    working_dir: /app
    volumes:
      - ./frontend:/app
    command: sh -c "npm install && npm run dev -- --host 0.0.0.0"
    ports:
      - "3000:3000"
    environment:
      - VITE_API_URL=http://localhost:8000/api
      - VITE_WS_URL=ws://localhost:8000
```

---

# 7. Run instructions

## Option A: Run locally without Docker

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Backend will run at:

```text
http://localhost:8000
```

Swagger docs:

```text
http://localhost:8000/docs
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Frontend will run at:

```text
http://localhost:3000
```

### Default admin login

```text
Email: admin@example.com
Password: admin123
```

---

# 8. Important integration notes

## NVIDIA PersonFlex / NIM
The code uses an OpenAI-compatible `/chat/completions` style call.

If your NVIDIA endpoint uses a different path or payload shape, update:

```python
backend/app/services/llm_nvidia.py
```

Especially:

```python
NVIDIA_BASE_URL
NVIDIA_MODEL
```

---

## Real voice support
Right now the starter kit supports:

- call creation
- live transcript-based conversation over WebSocket
- assistant reply generation
- call state handling
- opt-out handling

For real voice calls, you need to add:

### STT
Examples:
- Deepgram streaming
- Whisper streaming
- Azure Speech
- Google Speech-to-Text

### TTS
Examples:
- ElevenLabs
- Cartesia
- Azure Neural TTS
- Coqui / XTTS if self-hosted

### Audio transport
You can integrate with:

1. **Twilio Media Streams**
   - easiest for demo
   - bidirectional audio over WebSocket

2. **FreeSWITCH / Asterisk**
   - more control
   - can fork audio to WebSocket

3. **Vicidial**
   - possible but more complex
   - usually requires bridging through Asterisk / SIP / external media path

4. **WebRTC browser agent**
   - useful for testing
   - capture mic audio, send to backend, receive TTS audio back

---

# 9. Vicidial integration reality check

Vicidial is powerful, but it is not always designed as a clean modern AI voice bridge out of the box.

For a serious production setup, you likely want one of these:

## Best options

### Option 1: Vicidial dials call, then bridges to your AI media bridge
Use:
- Vicidial campaign
- Asterisk under the hood
- ARI / AGI / SIP transfer
- stream audio to your FastAPI voice engine

### Option 2: Use Twilio for AI voice first, then add Vicidial later
This is often faster for MVP:
- Twilio outbound call
- Twilio Media Streams
- WebSocket to backend
- STT → LLM → TTS

### Option 3: Use FreeSWITCH as the voice bridge
Very good for:
- realtime audio forking
- AI agents
- scalable voice infrastructure

---

# 10. What I recommend you build next

If you want this to become production-grade, add these next:

## Phase 1: Real voice MVP
Add:
- Deepgram STT
- ElevenLabs or Cartesia TTS
- Twilio Media Streams
- realtime websocket voice loop

## Phase 2: Better call engine
Add:
- interruption handling / barge-in
- endpointing
- silence timeout
- call summary
- outcome auto-classification
- disposition tagging

## Phase 3: Production data
Move from SQLite to:
- PostgreSQL
- Redis
- background workers

## Phase 4: Compliance
Add:
- DNC scrubbing
- timezone rules
- calling hours
- opt-out audit logs
- recording consent text
- AI disclosure settings

## Phase 5: Analytics
Add:
- connect rate
- talk time
- conversion rate
- objection analysis
- transcript search
- model latency metrics

---

# 11. My honest recommendation

If your goal is **fast demo**, do this:

- FastAPI backend
- React admin panel
- NVIDIA LLM
- WebSocket transcript demo
- SQLite

If your goal is **real product**, do this:

- FastAPI
- PostgreSQL
- Redis/Celery
- Twilio or FreeSWITCH first
- Deepgram + TTS
- then integrate Vicidial after the voice engine works

That is the cleanest path.

---

If you want, next I can give you one of these:

1. **Full realtime voice version** with Deepgram + ElevenLabs + Twilio  
2. **Vicidial-specific integration design** with exact bridge flow  
3. **PostgreSQL + Docker production version** of this code  
4. **Improved admin UI** with more pages: campaign analytics, transcripts, DNC manager  
5. **Complete repo ready for GitHub** with README and setup scripts

If you want, I can now generate the **real-time voice version** next.
