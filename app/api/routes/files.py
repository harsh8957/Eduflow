import hashlib
import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes.auth import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.utils import sanitize_filename
from app.models.database import Course, File as FileModel, User
from app.processing.document_processor import SUPPORTED_DOCUMENT_FORMATS
from app.processing.image_processor import SUPPORTED_IMAGE_FORMATS

logger = logging.getLogger(__name__)
router = APIRouter()

ALL_SUPPORTED = (
    {'.pdf'}
    | SUPPORTED_IMAGE_FORMATS
    | SUPPORTED_DOCUMENT_FORMATS
)
MAX_UPLOAD = 100 * 1024 * 1024  

def _file_type(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return "pdf"
    if ext in SUPPORTED_IMAGE_FORMATS:
        return "image"
    if ext in SUPPORTED_DOCUMENT_FORMATS:
        return "text"
    return "unknown"


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    course_id: str = Form(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a local file and associate it with a course.
    Saves to local storage and creates a File record in the database.
    """
    fname = sanitize_filename(file.filename, default="uploaded_file")
    ftype = _file_type(fname)
    if ftype == "unknown":
        raise HTTPException(
            status_code=415,
            detail=(
                "Unsupported file type. Supported extensions: "
                f"{', '.join(sorted(ALL_SUPPORTED))}"
            ),
        )

    course_result = await db.execute(
        select(Course.id).where(Course.id == course_id, Course.user_id == user.id)
    )
    if course_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Course not found")

    # Ensure user upload directory exists
    user_dir = Path(settings.UPLOAD_DIR) / user.id
    user_dir.mkdir(parents=True, exist_ok=True)

    # Save file with a unique, sanitized name
    unique_filename = f"{uuid.uuid4()}_{fname}"
    local_path = user_dir / unique_filename

    digest = hashlib.sha256()
    size = 0
    try:
        with open(local_path, "wb") as f:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Max: {MAX_UPLOAD // 1024 // 1024}MB",
                    )
                digest.update(chunk)
                f.write(chunk)
    except HTTPException:
        local_path.unlink(missing_ok=True)
        raise
    except Exception:
        local_path.unlink(missing_ok=True)
        logger.exception("Failed to save uploaded file for user %s", user.id)
        raise HTTPException(status_code=500, detail="Failed to save uploaded file")
    finally:
        await file.close()

    if size == 0:
        local_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    # Create DB record
    new_file = FileModel(
        id=str(uuid.uuid4()),
        user_id=user.id,
        course_id=course_id,
        drive_name=fname,
        mime_type=file.content_type,
        local_path=str(local_path),
        file_size=size,
        file_hash=digest.hexdigest(),
        detected_type=ftype,
        processing_status="pending"
    )

    try:
        db.add(new_file)
        await db.commit()
        await db.refresh(new_file)
    except Exception:
        await db.rollback()
        local_path.unlink(missing_ok=True)
        logger.exception("Failed to create file record for user %s", user.id)
        raise HTTPException(status_code=500, detail="Failed to save file record")

    return {
        "status": "success",
        "file_id": new_file.id,
        "file_name": fname,
        "processing_status": "pending"
    }


@router.get("/supported-formats")
async def get_supported_formats(_user=Depends(get_current_user)):
    return {
        "pdf": [".pdf"],
        "image": sorted(SUPPORTED_IMAGE_FORMATS),
        "document": sorted(SUPPORTED_DOCUMENT_FORMATS),
    }
