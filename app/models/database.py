"""
Database models for RealitySense AI
Production-ready version
"""

import os
import json
from datetime import datetime, date
from typing import Generator

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    Float,
    String,
    DateTime,
    Date,
    Text,
    ForeignKey,
    Index,
    JSON,
    event,
)
from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
    relationship,
    Session,
)

# =====================================================
# Database Configuration
# =====================================================

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./realitysense.db"
)

IS_SQLITE = DATABASE_URL.startswith("sqlite")

# Engine configuration
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
    pool_pre_ping=True,
    pool_recycle=1800,
    echo=False,  # Set True for debugging
)

# Enable Foreign Keys for SQLite
if IS_SQLITE:

    @event.listens_for(engine, "connect")
    def enable_sqlite_fk(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# Session Factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base Model
Base = declarative_base()


# =====================================================
# User Model
# =====================================================

class User(Base):
    """
    User account model
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)

    hashed_password = Column(String(255), nullable=False)

    full_name = Column(String(100), nullable=True)
    age = Column(Integer, nullable=True)

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    # Relationships
    daily_logs = relationship(
        "DailyLog",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    simulations = relationship(
        "Simulation",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    habit_metrics = relationship(
        "HabitMetric",
        back_populates="user",
        cascade="all, delete-orphan"
    )


# =====================================================
# Daily Logs Model
# =====================================================

class DailyLog(Base):
    """
    Daily behavioral tracking
    """

    __tablename__ = "daily_logs"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    date = Column(Date, default=date.today, nullable=False)

    # Core Habits
    study_hours = Column(Float, default=0.0)
    sleep_hours = Column(Float, default=7.0)
    exercise_minutes = Column(Float, default=0.0)
    screen_time_hours = Column(Float, default=0.0)
    skill_practice_hours = Column(Float, default=0.0)

    # Wellbeing
    mood_score = Column(Float, default=5.0)
    stress_level = Column(Float, default=5.0)

    # Productivity
    goal_completion = Column(Float, default=0.0)
    tasks_completed = Column(Integer, default=0)

    # Academic / Work
    gpa_score = Column(Float, nullable=True)
    work_quality = Column(Float, nullable=True)

    # Context
    notes = Column(Text, nullable=True)

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Relationship
    user = relationship("User", back_populates="daily_logs")


# Prevent duplicate logs per day
Index("idx_user_date", DailyLog.user_id, DailyLog.date, unique=True)


# =====================================================
# Simulation Results Model
# =====================================================

class Simulation(Base):
    """
    AI simulation storage
    """

    __tablename__ = "simulations"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    simulation_type = Column(String(50), nullable=False)

    scenario_description = Column(Text, nullable=True)

    time_horizon_days = Column(Integer, nullable=False)

    # Use JSON instead of Text
    input_parameters = Column(JSON, nullable=False)

    results = Column(JSON, nullable=False)

    probability_distribution = Column(JSON, nullable=True)

    model_confidence = Column(Float, nullable=True)

    risk_score = Column(Float, nullable=True)

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    user = relationship("User", back_populates="simulations")


# =====================================================
# Habit Metrics Model
# =====================================================

class HabitMetric(Base):
    """
    Aggregated behavioral analytics
    """

    __tablename__ = "habit_metrics"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    metric_type = Column(String(50), nullable=False)

    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)

    mean_value = Column(Float, nullable=False)

    std_value = Column(Float, nullable=False)

    trend_direction = Column(String(20), nullable=False)

    trend_strength = Column(Float, nullable=False)

    calculated_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    user = relationship("User", back_populates="habit_metrics")


# =====================================================
# Database Utilities
# =====================================================

def init_db() -> None:
    """
    Create all database tables
    """
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency
    """
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


def get_db_session() -> Session:
    """
    Manual session usage
    """
    return SessionLocal()