"""
Temporary SQLite database setup for demo records shown on the dashboard.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Any

from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session


SQLITE_URL = "sqlite:///temp.db"

engine = create_engine(SQLITE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base()


class HealthLog(Base):
    __tablename__ = "health_logs"
    id = Column(Integer, primary_key=True, index=True)
    component = Column(String, nullable=False)
    status = Column(String, nullable=False)
    message = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)


class ErrorLog(Base):
    __tablename__ = "error_logs"
    id = Column(Integer, primary_key=True, index=True)
    source = Column(String, nullable=False)
    level = Column(String, nullable=False)
    message = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)


class ResourceUtilization(Base):
    __tablename__ = "resource_utilization"
    id = Column(Integer, primary_key=True, index=True)
    resource = Column(String, nullable=False)
    utilization_percent = Column(Float, nullable=False)
    notes = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)


def init_db(seed: bool = True) -> None:
    """Create tables and seed demo data if empty."""
    Base.metadata.create_all(bind=engine)
    if not seed:
        return
    with SessionLocal() as session:
        # Only seed if tables are empty
        if session.query(HealthLog).count() == 0:
            session.add_all([
                HealthLog(component="api", status="healthy", message="API responding OK"),
                HealthLog(component="optimizer", status="operational", message="Running nominally"),
                HealthLog(component="decision_engine", status="operational", message="Producing recommendations"),
                HealthLog(component="scenario_engine", status="operational", message="Ready"),
            ])
        if session.query(ErrorLog).count() == 0:
            session.add_all([
                ErrorLog(source="scheduler", level="warning", message="Minor delay in task execution"),
                ErrorLog(source="ingestion", level="info", message="Recovered from transient network error"),
            ])
        if session.query(ResourceUtilization).count() == 0:
            session.add_all([
                ResourceUtilization(resource="track", utilization_percent=76.4, notes="Peak hour"),
                ResourceUtilization(resource="station", utilization_percent=81.2, notes="Platforms near capacity"),
                ResourceUtilization(resource="signal", utilization_percent=93.5, notes="High throughput"),
            ])
        session.commit()


def fetch_health_logs(limit: int = 20) -> List[Dict[str, Any]]:
    with SessionLocal() as session:
        rows = (
            session.query(HealthLog)
            .order_by(HealthLog.timestamp.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "component": r.component,
                "status": r.status,
                "message": r.message,
                "timestamp": r.timestamp.isoformat(),
            }
            for r in rows
        ]


def fetch_error_logs(limit: int = 50) -> List[Dict[str, Any]]:
    with SessionLocal() as session:
        rows = (
            session.query(ErrorLog)
            .order_by(ErrorLog.timestamp.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "source": r.source,
                "level": r.level,
                "message": r.message,
                "timestamp": r.timestamp.isoformat(),
            }
            for r in rows
        ]


def fetch_resource_utilization(limit: int = 50) -> List[Dict[str, Any]]:
    with SessionLocal() as session:
        rows = (
            session.query(ResourceUtilization)
            .order_by(ResourceUtilization.timestamp.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "resource": r.resource,
                "utilization_percent": r.utilization_percent,
                "notes": r.notes,
                "timestamp": r.timestamp.isoformat(),
            }
            for r in rows
        ]


