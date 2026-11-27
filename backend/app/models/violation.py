from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from ..core.database import Base


class Violation(Base):
    __tablename__ = "violations"

    id = Column(Integer, primary_key=True, index=True)
    junction_id = Column(Integer, ForeignKey("junctions.id"), nullable=False)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False)
    violation_type = Column(String(50))      # wrong_way / red_light / stop_line
    vehicle_id = Column(Integer, nullable=True)   # tracking ID
    vehicle_class = Column(String(30), nullable=True)  # car/bike/bus/truck
    frame_number = Column(Integer)
    timestamp_seconds = Column(Float)
    confidence = Column(Float)
    bbox_json = Column(JSON, nullable=True)  # [x1,y1,x2,y2]
    clip_path = Column(String(512), nullable=True)
    severity = Column(String(10), default="medium")  # low/medium/high
    created_at = Column(DateTime, default=datetime.utcnow)

    junction = relationship("Junction", back_populates="violations")
    video = relationship("Video", back_populates="violations")
