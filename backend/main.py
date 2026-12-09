
import logging
from pathlib import Path
from uuid import UUID, uuid4
from typing import Literal

import psycopg
from psycopg.rows import dict_row

from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    File,
    Form,
    Depends,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.database import get_connection
from backend.auth_routes import router as auth_router
from backend.auth import get_current_user, require_role
from backend.ai_routes import router as ai_router


# --------------------------------------------------
# LOGGING CONFIGURATION
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

app = FastAPI(
    title="CivicPulse AI",
    description="Intelligent Civic Complaint Management System",
    version="1.0.0"
)

app.include_router(auth_router)
app.include_router(ai_router)

from backend.officer_workspace import router as workspace_router
app.include_router(workspace_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_methods=["*"],
    allow_headers=["*"]
)


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

UPLOAD_DIR = ROOT / "uploads" / "complaints"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

Category = Literal[
    "blocked_drain",
    "flooding",
    "pothole",
    "illegal_dumping",
    "streetlight_out",
    "bad_odour"
]

Region = Literal["island", "mainland"]
Council = Literal["MBPP", "MBSP"]

ComplaintStatus = Literal[
    "submitted",
    "under_review",
    "in_progress",
    "resolved",
    "rejected"
]

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp"
}

MAX_IMAGE_SIZE = 5 * 1024 * 1024


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class StatusUpdate(BaseModel):
    status: ComplaintStatus


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/api/health")
def health():

    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")

        return {
            "status": "ok",
            "database": "connected",
            "ai_ready": False
        }

    except psycopg.Error:
        logger.exception("Database health check failed.")

        raise HTTPException(
            status_code=500,
            detail="Database connection failed."
        )


# --------------------------------------------------
# GET COMPLAINTS
# RESIDENT: OWN COMPLAINTS ONLY
# OFFICER: ALL COMPLAINTS
# --------------------------------------------------

@app.get("/api/complaints")
def get_complaints(
    current_user: dict = Depends(
        require_role("resident", "officer")
    )
):

    try:
        with get_connection() as connection:

            with connection.cursor(row_factory=dict_row) as cursor:

                if current_user["role"] == "officer":

                    cursor.execute("""
                        SELECT
                            complaint_id,
                            title,
                            description,
                            category,
                            latitude,
                            longitude,
                            address,
                            region,
                            council,
                            image_path,
                            status,
                            data_origin,
                            created_at,
                            updated_at,
                            resolved_at
                        FROM complaints
                        ORDER BY created_at DESC;
                    """)

                else:

                    cursor.execute("""
                        SELECT
                            complaint_id,
                            title,
                            description,
                            category,
                            latitude,
                            longitude,
                            address,
                            region,
                            council,
                            image_path,
                            status,
                            data_origin,
                            created_at,
                            updated_at,
                            resolved_at
                        FROM complaints
                        WHERE user_id = %s
                        ORDER BY created_at DESC;
                    """, (current_user["user_id"],))

                complaints = cursor.fetchall()

        return complaints

    except psycopg.Error:
        logger.exception("Unable to retrieve complaints.")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve complaints from the database."
        )


# --------------------------------------------------
# GET A SINGLE COMPLAINT
# RESIDENT: OWN COMPLAINT ONLY
# OFFICER: ANY COMPLAINT
# --------------------------------------------------

@app.get("/api/complaints/{complaint_id}")
def get_complaint(
    complaint_id: UUID,
    current_user: dict = Depends(
        require_role("resident", "officer")
    )
):

    try:
        with get_connection() as connection:

            with connection.cursor(row_factory=dict_row) as cursor:

                if current_user["role"] == "officer":

                    cursor.execute("""
                        SELECT *
                        FROM complaints
                        WHERE complaint_id = %s;
                    """, (complaint_id,))

                else:

                    cursor.execute("""
                        SELECT *
                        FROM complaints
                        WHERE complaint_id = %s
                        AND user_id = %s;
                    """, (
                        complaint_id,
                        current_user["user_id"]
                    ))

                complaint = cursor.fetchone()

        if complaint is None:
            raise HTTPException(
                status_code=404,
                detail="Complaint not found."
            )

        return complaint

    except HTTPException:
        raise

    except psycopg.Error:
        logger.exception("Unable to retrieve complaint.")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve complaint from the database."
        )


# --------------------------------------------------
# SUBMIT A NEW COMPLAINT
# RESIDENT ONLY
# --------------------------------------------------

@app.post("/api/complaints", status_code=201)
async def create_complaint(
    title: str = Form(...),
    description: str = Form(...),
    category: Category = Form(...),

    latitude: float | None = Form(None),
    longitude: float | None = Form(None),

    address: str | None = Form(None),
    region: Region | None = Form(None),
    council: Council | None = Form(None),

    image: UploadFile | None = File(None),

    current_user: dict = Depends(
        require_role("resident")
    )
):

    if not title.strip():
        raise HTTPException(
            status_code=400,
            detail="Complaint title cannot be empty."
        )

    if not description.strip():
        raise HTTPException(
            status_code=400,
            detail="Complaint description cannot be empty."
        )

    if (latitude is None) != (longitude is None):
        raise HTTPException(
            status_code=400,
            detail="Latitude and longitude must be provided together."
        )

    if latitude is not None and not -90 <= latitude <= 90:
        raise HTTPException(
            status_code=400,
            detail="Invalid latitude."
        )

    if longitude is not None and not -180 <= longitude <= 180:
        raise HTTPException(
            status_code=400,
            detail="Invalid longitude."
        )

    if latitude is not None and not (5.0 <= latitude <= 5.7 and 100.0 <= longitude <= 100.7):
        raise HTTPException(400, 'Location is outside the supported Penang area.')
    if region is not None or council is not None:
        if latitude is None or (region, council) not in {('island', 'MBPP'), ('mainland', 'MBSP')}:
            raise HTTPException(400, 'Location and region/council must agree.')

    complaint_id = uuid4()

    image_path = None
    saved_image = None

    try:

        # SAVE UPLOADED IMAGE

        if image is not None:

            extension = ALLOWED_IMAGE_TYPES.get(
                image.content_type
            )

            if extension is None:
                raise HTTPException(
                    status_code=400,
                    detail="Only JPG, PNG and WEBP images are allowed."
                )

            image_content = await image.read(
                MAX_IMAGE_SIZE + 1
            )

            if len(image_content) > MAX_IMAGE_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail="Image must not exceed 5 MB."
                )

            filename = f"{complaint_id}{extension}"

            saved_image = UPLOAD_DIR / filename

            saved_image.write_bytes(image_content)

            image_path = f"uploads/complaints/{filename}"

        # INSERT COMPLAINT WITH RESIDENT USER ID

        with get_connection() as connection:

            with connection.cursor(row_factory=dict_row) as cursor:

                cursor.execute(
                    """
                    INSERT INTO complaints (
                        complaint_id,
                        user_id,
                        title,
                        description,
                        category,
                        latitude,
                        longitude,
                        address,
                        region,
                        council,
                        image_path,
                        status,
                        data_origin
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        'submitted',
                        'resident_submission'
                    )
                    RETURNING *;
                    """,
                    (
                        complaint_id,
                        current_user["user_id"],
                        title.strip(),
                        description.strip(),
                        category,
                        latitude,
                        longitude,
                        address,
                        region,
                        council,
                        image_path
                    )
                )

                new_complaint = cursor.fetchone()

        logger.info(
            "Complaint submitted by resident %s: %s",
            current_user["user_id"],
            complaint_id
        )

        return {
            "message": "Complaint submitted successfully.",
            "complaint": new_complaint
        }

    except HTTPException:
        if saved_image and saved_image.exists():
            saved_image.unlink()

        raise

    except Exception:
        logger.exception("Complaint submission failed.")

        if saved_image and saved_image.exists():
            saved_image.unlink()

        raise HTTPException(
            status_code=500,
            detail="Complaint submission failed. Please try again."
        )

    finally:
        if image is not None:
            await image.close()


# --------------------------------------------------
# UPDATE COMPLAINT STATUS
# OFFICER ONLY
# --------------------------------------------------

@app.patch("/api/complaints/{complaint_id}/status")
def update_complaint_status(
    complaint_id: UUID,
    update: StatusUpdate,

    current_user: dict = Depends(
        require_role("officer")
    )
):

    try:
        with get_connection() as connection:

            with connection.cursor(row_factory=dict_row) as cursor:

                cursor.execute(
                    """
                    UPDATE complaints
                    SET
                        status = %s,
                        updated_at = CURRENT_TIMESTAMP,
                        resolved_at = CASE
                            WHEN %s = 'resolved'
                                THEN COALESCE(
                                    resolved_at,
                                    CURRENT_TIMESTAMP
                                )
                            ELSE NULL
                        END
                    WHERE complaint_id = %s
                    RETURNING *;
                    """,
                    (
                        update.status,
                        update.status,
                        complaint_id
                    )
                )

                updated_complaint = cursor.fetchone()

                if updated_complaint is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Complaint not found."
                    )

        logger.info(
            "Officer %s updated complaint %s to %s",
            current_user["user_id"],
            complaint_id,
            update.status
        )

        return {
            "message": "Complaint status updated successfully.",
            "complaint": updated_complaint
        }

    except HTTPException:
        raise

    except psycopg.Error:
        logger.exception(
            "Database error while updating complaint status."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to update complaint status."
        )
