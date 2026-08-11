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
