"""
SafeCircle API — main entry point.

Run locally:
    uvicorn app.main:app --reload

Then open:
    http://localhost:8000/docs    -> interactive API docs
    http://localhost:8000/track/{token} -> live tracking page (contact view)
"""
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from . import models
from .routes import auth, contacts, sessions, verify

# Create tables on startup (for production, use Alembic migrations instead).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SafeCircle API",
    version="0.1.0",
    description="Bezbednosna aplikacija za sigurno upoznavanje — SafeDate, SOS, verifikacija slike.",
)

# Allow the React Native app (any origin in dev) to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(contacts.router)
app.include_router(sessions.router)
app.include_router(verify.router)

STATIC_DIR = Path(__file__).parent / "static"


@app.get("/")
def root():
    return {"app": "SafeCircle", "status": "ok", "docs": "/docs"}


@app.get("/track/{token}")
def track_page(token: str):
    """Serve the live tracking HTML page to the contact."""
    return FileResponse(STATIC_DIR / "track.html")


@app.get("/api/track-by-token/{token}")
def track_by_token(token: str, db: Session = Depends(get_db)):
    """
    Resolve a share token to live session data. This is what the tracking
    page polls. Public on purpose — the unguessable token is the credential.
    """
    session = db.query(models.SafeSession).filter_by(share_token=token).first()
    if not session:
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
