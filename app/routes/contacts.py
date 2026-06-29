"""Trusted contacts — the people who can track a SafeDate session."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..security import get_current_user
from .. import models, schemas

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get("", response_model=list[schemas.ContactOut])
def list_contacts(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(models.TrustedContact).filter_by(user_id=user.id).all()


@router.post("", response_model=schemas.ContactOut)
def add_contact(body: schemas.ContactIn, user=Depends(get_current_user),
                db: Session = Depends(get_db)):
    contact = models.TrustedContact(user_id=user.id, name=body.name, phone=body.phone)
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


@router.delete("/{contact_id}")
def delete_contact(contact_id: str, user=Depends(get_current_user),
                   db: Session = Depends(get_db)):
    contact = db.get(models.TrustedContact, contact_id)
    if not contact or contact.user_id != user.id:
        raise HTTPException(404, "Contact not found")
    db.delete(contact)
    db.commit()
    return {"deleted": True}
