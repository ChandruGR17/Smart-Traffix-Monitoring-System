from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from ..core.database import Base


class Video(Base):
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True)
    junction_id = Column(Integer, ForeignKey("junctions.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    original_path = Column(String(512))
    processed_path = Column(String(512), nullable=True)
    thumbnail_path = Column(String(512), nullable=True)
    status = Column(String(20), default="pending")  # pending/processing/done/failed
    duration_seconds = Column(Float, nullable=True)
    frame_count = Column(Integer, nullable=True)
    fps = Column(Float, nullable=True)
    resolution = Column(String(20), nullable=True)
    processing_progress = Column(Float, default=0.0)
    processing_log = Column(Text, nullable=True)
    analysis_summary = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)

    junction = relationship("Junction", back_populates="videos")
    violations = relationship("Violation", back_populates="video")
    near_misses = relationship("NearMiss", back_populates="video")
