from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from ..core.database import Base


class Junction(Base):
    __tablename__ = "junctions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    location = Column(String(255))
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    danger_fingerprint = Column(JSON, nullable=True)  # JSON blob
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    videos = relationship("Video", back_populates="junction")
    violations = relationship("Violation", back_populates="junction")
    near_misses = relationship("NearMiss", back_populates="junction")
    risk_snapshots = relationship("RiskSnapshot", back_populates="junction")


class RiskSnapshot(Base):
    __tablename__ = "risk_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    junction_id = Column(Integer, ForeignKey("junctions.id"), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    risk_level = Column(String(10))          # Low / Medium / High
    risk_score = Column(Float)               # 0.0 – 1.0
    near_miss_count = Column(Integer, default=0)
    violation_count = Column(Integer, default=0)
    vehicle_count = Column(Integer, default=0)
    avg_speed = Column(Float, default=0.0)
    features_json = Column(JSON, nullable=True)
    forecast_window_minutes = Column(Integer, default=15)

    junction = relationship("Junction", back_populates="risk_snapshots")
