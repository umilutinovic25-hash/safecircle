"""Auth routes: register, login."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas, security

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=schemas.TokenOut)
def register(body: schemas.RegisterIn, db: Session = Depends(get_db)):
    if db.query(models.User).filter_by(email=body.email).first():
        raise HTTPException(400, "Email already registered")
    user = models.User(
        email=body.email,
        display_name=body.display_name,
        phone=body.phone,
        hashed_password=security.hash_password(body.password),
    )
    db.add(user)
    db.commit()
    return schemas.TokenOut(access_token=security.create_token(user.id))


@router.post("/login", response_model=schemas.TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # OAuth2 form uses "username" — we treat it as email.
    user = db.query(models.User).filter_by(email=form.username).first()
    if not user or not security.verify_password(form.password, user.hashed_password):
        raise HTTPException(401, "Incorrect email or password")
    return schemas.TokenOut(access_token=security.create_token(user.id))
