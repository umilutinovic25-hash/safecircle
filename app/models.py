"""
ORM models — the six tables that make up the SafeCircle MVP.

Privacy note: location_pings and sos_events hold sensitive location data.
A background job (see app/jobs.py) purges pings older than 24h and pings
belonging to ended sessions.
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base


def _uuid():
    return str(uuid.uuid4())


def _now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=_uuid)
    email = Column(String, unique=True, nullable=False, index=True)
    phone = Column(String, nullable=True)
    display_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    phone_verified = Column(Integer, default=0)  # 0/1 bool
    created_at = Column(DateTime, default=_now)

    contacts = relationship("TrustedContact", back_populates="user", cascade="all, delete-orphan")
    sessions = relationship("SafeSession", back_populates="user", cascade="all, delete-orphan")


class TrustedContact(Base):
    __tablename__ = "trusted_contacts"
    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    created_at = Column(DateTime, default=_now)

    user = relationship("User", back_populates="contacts")


class SafeSession(Base):
    __tablename__ = "safe_sessions"
    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    contact_id = Column(String, ForeignKey("trusted_contacts.id"), nullable=False)
    # public token used in the share/track link so the contact needs no account
    share_token = Column(String, unique=True, default=_uuid, index=True)
    status = Column(String, default="active")  # active | completed | expired
    created_at = Column(DateTime, default=_now)
    expires_at = Column(DateTime, nullable=False)
    last_checkin_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="sessions")
    contact = relationship("TrustedContact")
    pings = relationship("LocationPing", back_populates="session", cascade="all, delete-orphan")
    sos_events = relationship("SosEvent", back_populates="session", cascade="all, delete-orphan")


class LocationPing(Base):
    __tablename__ = "location_pings"
    id = Column(String, primary_key=True, default=_uuid)
    session_id = Column(String, ForeignKey("safe_sessions.id"), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    pinged_at = Column(DateTime, default=_now)

    session = relationship("SafeSession", back_populates="pings")


class SosEvent(Base):
    __tablename__ = "sos_events"
    id = Column(String, primary_key=True, default=_uuid)
    session_id = Column(String, ForeignKey("safe_sessions.id"), nullable=False)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    fired_at = Column(DateTime, default=_now)

    session = relationship("SafeSession", back_populates="sos_events")


class ImageCheck(Base):
    __tablename__ = "image_checks"
    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    result = Column(String, nullable=False)  # authentic | suspicious | inconclusive
    match_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now)
