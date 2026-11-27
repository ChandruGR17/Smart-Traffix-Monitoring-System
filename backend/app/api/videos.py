"""
Video Upload & Processing routes
"""
import os
import shutil
import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..models.video import Video
from ..models.violation import Violation
from ..models.near_miss import NearMiss
from ..schemas.analysis import VideoOut, ViolationOut, NearMissOut
from ..services.analysis_pipeline import AnalysisPipeline

router = APIRouter(prefix="/videos", tags=["videos"])


def _run_pipeline(video_id: int, db_url: str):
    """Background task – runs in a separate thread."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        pipeline = AnalysisPipeline(db=db)
        pipeline.run(video_id)
    finally:
        db.close()


@router.post("/upload", response_model=VideoOut, status_code=201)
async def upload_video(
    background_tasks: BackgroundTasks,
    junction_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv")):
        raise HTTPException(400, "Only MP4/AVI/MOV/MKV files are accepted")

    dest = settings.UPLOAD_DIR / f"{uuid.uuid4().hex}_{file.filename}"
    with open(dest, "wb") as fh:
        shutil.copyfileobj(file.file, fh)

    video = Video(
        junction_id=junction_id,
        filename=file.filename,
        original_path=str(dest),
        status="pending",
    )
    db.add(video)
    db.commit()
    db.refresh(video)

    # Kick off background processing
    background_tasks.add_task(_run_pipeline, video.id, settings.DATABASE_URL)

    return video


@router.get("/", response_model=List[VideoOut])
def list_videos(junction_id: int = None, db: Session = Depends(get_db)):
    q = db.query(Video)
    if junction_id:
        q = q.filter(Video.junction_id == junction_id)
    return q.order_by(Video.created_at.desc()).all()


@router.get("/{video_id}", response_model=VideoOut)
def get_video(video_id: int, db: Session = Depends(get_db)):
    v = db.query(Video).get(video_id)
    if not v:
        raise HTTPException(404, "Video not found")
    return v


@router.get("/{video_id}/stream")
def stream_video(video_id: int, processed: bool = False, db: Session = Depends(get_db)):
    v = db.query(Video).get(video_id)
    if not v:
        raise HTTPException(404)
    path = v.processed_path if (processed and v.processed_path) else v.original_path
    if not path or not Path(path).exists():
        raise HTTPException(404, "File not found on disk")
    return FileResponse(path, media_type="video/mp4")


@router.get("/{video_id}/violations", response_model=List[ViolationOut])
def video_violations(video_id: int, db: Session = Depends(get_db)):
    return db.query(Violation).filter(Violation.video_id == video_id).all()


@router.get("/{video_id}/near-misses", response_model=List[NearMissOut])
def video_near_misses(video_id: int, db: Session = Depends(get_db)):
    return db.query(NearMiss).filter(NearMiss.video_id == video_id).all()


@router.delete("/{video_id}", status_code=204)
def delete_video(video_id: int, db: Session = Depends(get_db)):
    v = db.query(Video).get(video_id)
    if not v:
        raise HTTPException(404)
    if v.original_path and Path(v.original_path).exists():
        os.remove(v.original_path)
    db.delete(v)
    db.commit()
