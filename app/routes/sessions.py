"""
SafeDate session flow — the heart of the app.

Lifecycle:
  1. POST /sessions          -> user starts a session, contact gets an SMS w/ track link
  2. POST /sessions/{id}/ping -> phone posts location every ~30s (authenticated)
  3. GET  /sessions/{id}/track?token=... -> contact watches live (no account needed)
  4. POST /sessions/{id}/checkin -> user taps "I'm OK"
  5. POST /sessions/{id}/end  -> user ends; location pings are purged
"""
import os
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..security import get_current_user
from .. import models, schemas
from ..services import notify

router = APIRouter(prefix="/sessions", tags=["sessions"])

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")


def _track_url(token: str) -> str:
    return f"{BASE_URL}/track/{token}"


def _now():
    return datetime.now(timezone.utc)


@router.post("", response_model=schemas.SessionOut)
def start_session(body: schemas.SessionStartIn, user=Depends(get_current_user),
                  db: Session = Depends(get_db)):
    contact = db.get(models.TrustedContact, body.contact_id)
    if not contact or contact.user_id != user.id:
        raise HTTPException(404, "Contact not found")

    session = models.SafeSession(
        user_id=user.id,
        contact_id=contact.id,
        expires_at=_now() + timedelta(hours=body.duration_hours),
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    notify.notify_session_started(
        contact.name, contact.phone, user.display_name, _track_url(session.share_token)
    )

    return schemas.SessionOut(
        id=session.id,
        status=session.status,
        share_token=session.share_token,
        expires_at=session.expires_at,
        track_url=_track_url(session.share_token),
    )


@router.post("/{session_id}/ping")
def post_ping(session_id: str, body: schemas.PingIn,
              user=Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.get(models.SafeSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(404, "Session not found")
    if session.status != "active":
        raise HTTPException(400, "Session is not active")
    db.add(models.LocationPing(session_id=session.id, lat=body.lat, lng=body.lng))
    db.commit()
    return {"ok": True}


@router.post("/{session_id}/checkin")
def checkin(session_id: str, user=Depends(get_current_user),
            db: Session = Depends(get_db)):
    session = db.get(models.SafeSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(404, "Session not found")
    session.last_checkin_at = _now()
    db.commit()
    return {"ok": True, "checked_in_at": session.last_checkin_at}


@router.post("/{session_id}/sos", tags=["sos"])
def trigger_sos(session_id: str, body: schemas.SosIn,
                user=Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.get(models.SafeSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(404, "Session not found")

    db.add(models.SosEvent(session_id=session.id, lat=body.lat, lng=body.lng))
    db.commit()

    contact = session.contact
    notify.notify_sos(
        contact.name, contact.phone, user.display_name,
        _track_url(session.share_token), body.lat, body.lng,
    )
    # Phone can open this tel: link to dial emergency services directly.
    return {"ok": True, "emergency_dial": "tel:192"}  # 192 = police (Serbia)


@router.post("/{session_id}/end")
def end_session(session_id: str, user=Depends(get_current_user),
                db: Session = Depends(get_db)):
    session = db.get(models.SafeSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(404, "Session not found")
    session.status = "completed"
    # Privacy: drop the location trail as soon as the session ends.
    db.query(models.LocationPing).filter_by(session_id=session.id).delete()
    db.commit()
    return {"ok": True, "status": session.status}


@router.get("/{session_id}/track")
def track_json(session_id: str, token: str = Query(...), db: Session = Depends(get_db)):
    """
    Public endpoint the contact's browser polls. Auth is the unguessable
    share_token, not a login — so the contact needs no account.
    """
    session = db.get(models.SafeSession, session_id)
    if not session or session.share_token != token:
        raise HTTPException(404, "Session not found")

    latest = (
        db.query(models.LocationPing)
        .filter_by(session_id=session.id)
        .order_by(models.LocationPing.pinged_at.desc())
        .first()
    )
    return {
        "status": session.status,
        "expires_at": session.expires_at,
        "last_checkin_at": session.last_checkin_at,
        "latest": (
            {"lat": latest.lat, "lng": latest.lng, "at": latest.pinged_at}
            if latest else None
        ),
    }
