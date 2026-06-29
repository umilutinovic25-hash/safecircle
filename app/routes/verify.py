"""Image verification route — upload a profile photo, get an authenticity check."""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..security import get_current_user
from .. import models, schemas
from ..services import verify

router = APIRouter(prefix="/verify", tags=["verify"])

MAX_BYTES = 8 * 1024 * 1024  # 8 MB


@router.post("/image", response_model=schemas.ImageCheckOut)
async def verify_image(file: UploadFile = File(...),
                       user=Depends(get_current_user), db: Session = Depends(get_db)):
    if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(400, "Only JPEG, PNG or WebP images are accepted")
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(400, "Image too large (max 8 MB)")

    result = verify.verify_image(data)
    db.add(models.ImageCheck(
        user_id=user.id, result=result["result"], match_count=result["match_count"]
    ))
    db.commit()
    return result
