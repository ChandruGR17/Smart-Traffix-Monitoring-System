from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from ..core.database import Base


class NearMiss(Base):
    __tablename__ = "near_misses"

    id = Column(Integer, primary_key=True, index=True)
    junction_id = Column(Integer, ForeignKey("junctions.id"), nullable=False)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False)
    vehicle_id_a = Column(Integer)
    vehicle_id_b = Column(Integer)
    vehicle_class_a = Column(String(30), nullable=True)
    vehicle_class_b = Column(String(30), nullable=True)
    interaction_type = Column(String(50))  # crossing/following/merging/overtaking
    ttc_value = Column(Float)             # Time-to-Collision (seconds)
    pet_value = Column(Float, nullable=True)  # Post-Encroachment Time
    severity = Column(String(10))         # low/medium/high/critical
    frame_start = Column(Integer)
    frame_end = Column(Integer)
    timestamp_start = Column(Float)
    timestamp_end = Column(Float)
    min_distance_px = Column(Float, nullable=True)
    clip_path = Column(String(512), nullable=True)
    thumbnail_path = Column(String(512), nullable=True)
    bbox_a_json = Column(JSON, nullable=True)
    bbox_b_json = Column(JSON, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    junction = relationship("Junction", back_populates="near_misses")
    video = relationship("Video", back_populates="near_misses")
