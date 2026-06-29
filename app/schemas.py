"""Pydantic schemas — request bodies and response shapes."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


# ---- Auth ----
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    display_name: str
    phone: Optional[str] = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---- Contacts ----
class ContactIn(BaseModel):
    name: str
    phone: str


class ContactOut(BaseModel):
    id: str
    name: str
    phone: str

    class Config:
        from_attributes = True


# ---- Sessions ----
class SessionStartIn(BaseModel):
    contact_id: str
    duration_hours: int = Field(default=2, ge=1, le=12)


class SessionOut(BaseModel):
    id: str
    status: str
    share_token: str
    expires_at: datetime
    track_url: str

    class Config:
        from_attributes = True


class PingIn(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class SosIn(BaseModel):
    lat: Optional[float] = None
    lng: Optional[float] = None


# ---- Image verification ----
class ImageCheckOut(BaseModel):
    result: str
    match_count: int
    detail: str
