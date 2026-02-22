"""
Pydantic schemas for API request/response validation
RealitySense AI - Production Ready (Pydantic v2)
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr
from enum import Enum


# =====================================================
# Common Base Config (Pydantic v2)
# =====================================================

class ORMModel(BaseModel):
    model_config = {
        "from_attributes": True
    }


# =====================================================
# Enums
# =====================================================

class SimulationType(str, Enum):
    gpa = "gpa"
    career = "career"
    health = "health"
    general = "general"


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


# =====================================================
# User Schemas
# =====================================================

class UserBase(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=10, le=100)


class UserCreate(UserBase):
    password: str = Field(min_length=6, max_length=128)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=10, le=100)


class UserResponse(UserBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class RefreshToken(BaseModel):
    refresh_token: str


# =====================================================
# Daily Log Schemas
# =====================================================

class DailyLogBase(BaseModel):

    date: Optional[date] = None

    study_hours: float = Field(default=0, ge=0, le=24)
    sleep_hours: float = Field(default=7, ge=0, le=24)
    exercise_minutes: float = Field(default=0, ge=0, le=1440)
    screen_time_hours: float = Field(default=0, ge=0, le=24)
    skill_practice_hours: float = Field(default=0, ge=0, le=24)

    mood_score: float = Field(default=5, ge=1, le=10)
    stress_level: float = Field(default=5, ge=1, le=10)

    goal_completion: float = Field(default=0, ge=0, le=100)
    tasks_completed: int = Field(default=0, ge=0)

    gpa_score: Optional[float] = Field(default=None, ge=0, le=10)
    work_quality: Optional[float] = Field(default=None, ge=1, le=10)

    notes: Optional[str] = Field(default=None, max_length=1000)


class DailyLogCreate(DailyLogBase):
    pass


class DailyLogUpdate(BaseModel):

    study_hours: Optional[float] = Field(default=None, ge=0, le=24)
    sleep_hours: Optional[float] = Field(default=None, ge=0, le=24)
    exercise_minutes: Optional[float] = Field(default=None, ge=0, le=1440)
    screen_time_hours: Optional[float] = Field(default=None, ge=0, le=24)
    skill_practice_hours: Optional[float] = Field(default=None, ge=0, le=24)

    mood_score: Optional[float] = Field(default=None, ge=1, le=10)
    stress_level: Optional[float] = Field(default=None, ge=1, le=10)

    goal_completion: Optional[float] = Field(default=None, ge=0, le=100)
    tasks_completed: Optional[int] = Field(default=None, ge=0)

    gpa_score: Optional[float] = Field(default=None, ge=0, le=10)
    work_quality: Optional[float] = Field(default=None, ge=1, le=10)

    notes: Optional[str] = Field(default=None, max_length=1000)


class DailyLogResponse(DailyLogBase, ORMModel):

    id: int
    user_id: int
    created_at: datetime


class DailyLogList(BaseModel):

    total: int
    logs: List[DailyLogResponse]


# =====================================================
# Simulation Schemas
# =====================================================

class SimulationInput(BaseModel):

    simulation_type: SimulationType
    scenario_description: str = Field(min_length=5, max_length=1000)
    time_horizon_days: int = Field(default=90, ge=1, le=365)

    # Behavior Changes
    study_hours_change: Optional[float] = 0
    sleep_hours_change: Optional[float] = 0
    exercise_change: Optional[float] = 0
    skill_practice_change: Optional[float] = 0

    lifestyle_factor: Optional[float] = Field(default=1.0, ge=0.5, le=2.0)

    # GPA
    target_gpa: Optional[float] = Field(default=None, ge=0, le=10)

    # Career
    skill_focus: Optional[str] = None
    job_search_intensity: Optional[float] = Field(default=1.0, ge=0.1, le=3.0)


class SimulationResult(BaseModel):

    simulation_id: int
    simulation_type: SimulationType
    scenario_description: str
    time_horizon_days: int

    primary_prediction: float
    prediction_unit: str

    confidence_interval: tuple[float, float]

    probability_distribution: Dict[str, float]

    risk_score: float
    risk_level: RiskLevel
    risk_factors: List[str]

    recommendations: List[str]

    model_confidence: float
    model_caveats: List[str]


class SimulationHistory(ORMModel):

    id: int
    simulation_type: SimulationType
    scenario_description: str
    created_at: datetime
    risk_score: float
    primary_prediction: float


class SimulationList(BaseModel):

    total: int
    simulations: List[SimulationHistory]


# =====================================================
# Analytics Schemas
# =====================================================

class AnalyticsSummary(BaseModel):

    user_id: int
    period_days: int

    average_metrics: Dict[str, float]

    trends: Dict[str, Dict[str, Any]]

    productivity_score: float
    consistency_score: float
    wellbeing_index: float

    predicted_outcomes: Dict[str, Dict[str, Any]]


class TrendData(BaseModel):

    metric: str
    dates: List[date]
    values: List[float]
    trend_direction: str
    trend_strength: float


# =====================================================
# Pagination / Generic Responses
# =====================================================

class PaginationParams(BaseModel):

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


class APIResponse(BaseModel):

    success: bool
    message: str
    data: Optional[Any] = None