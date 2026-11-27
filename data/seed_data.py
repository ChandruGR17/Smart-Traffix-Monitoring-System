"""
Seed the database with realistic synthetic data for 3 junctions.
Run with: python -m data.seed_data
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import random
import math
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.core.database import Base
from backend.app.models.junction import Junction, RiskSnapshot
from backend.app.models.video import Video
from backend.app.models.violation import Violation
from backend.app.models.near_miss import NearMiss

DATABASE_URL = "sqlite:///./traffix.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Base.metadata.create_all(bind=engine)
Session = sessionmaker(bind=engine)
db = Session()

random.seed(42)

# ── Junctions ──────────────────────────────────────────────────────────────────
JUNCTIONS = [
    {
        "name": "MG Road & Brigade Road",
        "location": "Bengaluru Central",
        "latitude": 12.9757,
        "longitude": 77.6097,
        "description": "High-traffic urban junction with heavy pedestrian crossings",
    },
    {
        "name": "Silk Board Junction",
        "location": "Electronic City, Bengaluru",
        "latitude": 12.9177,
        "longitude": 77.6230,
        "description": "One of Bengaluru's most congested junctions",
    },
    {
        "name": "KR Puram Signal",
        "location": "KR Puram, Bengaluru",
        "latitude": 13.0127,
        "longitude": 77.6966,
        "description": "Eastern Bengaluru flyover junction with high truck movement",
    },
]

VIOLATION_TYPES = ["wrong_way", "stop_line", "red_light"]
VEHICLE_CLASSES = ["car", "motorbike", "bus", "truck", "bicycle"]
INTERACTION_TYPES = ["crossing", "following", "merging", "overtaking"]
NM_SEVERITIES = ["low", "medium", "high", "critical"]
RISK_LEVELS = ["Low", "Medium", "High"]
SEVERITY_MAP = {"wrong_way": "high", "stop_line": "medium", "red_light": "medium"}


def rand_ts(base_days_ago=30):
    delta = timedelta(
        days=random.randint(0, base_days_ago),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return datetime.utcnow() - delta


def create_junctions():
    junctions = []
    for jd in JUNCTIONS:
        j = Junction(**jd)
        db.add(j)
        db.flush()
        junctions.append(j)
    db.commit()
    print(f"Created {len(junctions)} junctions")
    return junctions


def create_videos(junctions):
    videos = []
    for j in junctions:
        for i in range(random.randint(3, 6)):
            ts = rand_ts(30)
            duration = random.uniform(60, 600)
            fps = 25.0
            fc = int(duration * fps)
            v = Video(
                junction_id=j.id,
                filename=f"{j.name.replace(' ', '_')}_{i+1}.mp4",
                original_path=f"/data/videos/{j.id}/{i+1}.mp4",
                processed_path=f"/data/processed/{j.id}/{i+1}_annotated.mp4",
                status="done",
                duration_seconds=duration,
                frame_count=fc,
                fps=fps,
                resolution="1920x1080",
                processing_progress=1.0,
                created_at=ts,
                processed_at=ts + timedelta(minutes=random.randint(2, 10)),
            )
            db.add(v)
            db.flush()
            videos.append(v)
    db.commit()
    print(f"Created {len(videos)} videos")
    return videos


def create_violations(junctions, videos):
    total = 0
    for j in junctions:
        jvids = [v for v in videos if v.junction_id == j.id]
        # More violations for Silk Board
        n = 80 if "Silk" in j.name else 40
        for _ in range(n):
            vid = random.choice(jvids)
            vtype = random.choice(VIOLATION_TYPES)
            ts_sec = random.uniform(0, vid.duration_seconds or 300)
            db.add(Violation(
                junction_id=j.id,
                video_id=vid.id,
                violation_type=vtype,
                vehicle_id=random.randint(1, 30),
                vehicle_class=random.choice(VEHICLE_CLASSES),
                frame_number=int(ts_sec * 25),
                timestamp_seconds=ts_sec,
                confidence=random.uniform(0.65, 0.98),
                bbox_json=[
                    random.randint(0, 1600),
                    random.randint(0, 800),
                    random.randint(100, 300),
                    random.randint(60, 150),
                ],
                severity=SEVERITY_MAP[vtype],
                created_at=vid.created_at + timedelta(seconds=ts_sec),
            ))
            total += 1
    db.commit()
    print(f"Created {total} violations")


def create_near_misses(junctions, videos):
    total = 0
    for j in junctions:
        jvids = [v for v in videos if v.junction_id == j.id]
        # MG Road has most near-misses (hidden danger)
        n = 90 if "MG" in j.name else (60 if "Silk" in j.name else 30)
        for _ in range(n):
            vid = random.choice(jvids)
            ts_start = random.uniform(0, (vid.duration_seconds or 300) - 5)
            ts_end = ts_start + random.uniform(1, 5)
            ttc = random.uniform(0.3, 1.5)
            severity = (
                "critical" if ttc < 0.5 else
                "high" if ttc < 1.0 else
                "medium" if ttc < 1.3 else "low"
            )
            db.add(NearMiss(
                junction_id=j.id,
                video_id=vid.id,
                vehicle_id_a=random.randint(1, 20),
                vehicle_id_b=random.randint(21, 40),
                vehicle_class_a=random.choice(VEHICLE_CLASSES),
                vehicle_class_b=random.choice(VEHICLE_CLASSES),
                interaction_type=random.choice(INTERACTION_TYPES),
                ttc_value=round(ttc, 3),
                pet_value=round(random.uniform(0.5, 3.0), 3),
                severity=severity,
                frame_start=int(ts_start * 25),
                frame_end=int(ts_end * 25),
                timestamp_start=ts_start,
                timestamp_end=ts_end,
                min_distance_px=round(random.uniform(10, 80), 1),
                clip_path=None,
                thumbnail_path=None,
                bbox_a_json=[100, 200, 160, 240],
                bbox_b_json=[140, 210, 200, 250],
                created_at=vid.created_at + timedelta(seconds=ts_start),
            ))
            total += 1
    db.commit()
    print(f"Created {total} near-miss events")


def create_risk_snapshots(junctions):
    total = 0
    for j in junctions:
        base_risk = 0.6 if "MG" in j.name else (0.5 if "Silk" in j.name else 0.35)
        for days_ago in range(30, -1, -1):
            for hour in range(0, 24, 2):
                rush = hour in (7, 8, 9, 17, 18, 19)
                score = base_risk + (0.2 if rush else -0.1) + random.uniform(-0.15, 0.15)
                score = max(0.0, min(1.0, score))
                level = "High" if score > 0.65 else ("Medium" if score > 0.4 else "Low")
                ts = datetime.utcnow() - timedelta(days=days_ago, hours=hour)
                db.add(RiskSnapshot(
                    junction_id=j.id,
                    timestamp=ts,
                    risk_level=level,
                    risk_score=round(score, 4),
                    near_miss_count=random.randint(0, 15),
                    violation_count=random.randint(0, 10),
                    vehicle_count=random.randint(20, 300),
                    avg_speed=round(random.uniform(10, 60), 1),
                    forecast_window_minutes=15,
                ))
                total += 1
    db.commit()
    print(f"Created {total} risk snapshots")


if __name__ == "__main__":
    print("Seeding Traffix database...")
    # Clear existing data
    db.query(NearMiss).delete()
    db.query(Violation).delete()
    db.query(RiskSnapshot).delete()
    db.query(Video).delete()
    db.query(Junction).delete()
    db.commit()

    junctions = create_junctions()
    videos = create_videos(junctions)
    create_violations(junctions, videos)
    create_near_misses(junctions, videos)
    create_risk_snapshots(junctions)
    print("Seeding complete.")
