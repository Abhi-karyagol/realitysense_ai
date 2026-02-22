"""
Analytics and Insights Router
RealitySense AI - Production Ready
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, List, Any
from datetime import date, timedelta

from sqlalchemy import asc, desc

from app.models.database import get_db, DailyLog
from app.models.schemas import AnalyticsSummary, TrendData
from app.routers.users import get_current_user
from app.services.data_processor import DataProcessor
from app.models.ml_models import BehavioralModel
import numpy as np


router = APIRouter(prefix="/analytics", tags=["Analytics"])

behavioral_model = BehavioralModel()


# =====================================================
# Health Check
# =====================================================

@router.get("/health")
async def health_check():

    return {
        "status": "healthy",
        "service": "RealitySense AI Analytics",
        "date": str(date.today())
    }


# =====================================================
# Analytics Summary
# =====================================================

@router.get("/summary", response_model=AnalyticsSummary)
async def get_analytics_summary(
    period_days: int = 30,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    user = current_user

    start_date = date.today() - timedelta(days=period_days)

    logs = (
        db.query(DailyLog)
        .filter(
            DailyLog.user_id == user.id,
            DailyLog.date >= start_date
        )
        .order_by(asc(DailyLog.date))
        .all()
    )

    if not logs:

        return AnalyticsSummary(
            user_id=user.id,
            period_days=period_days,
            average_metrics={},
            trends={},
            productivity_score=0,
            consistency_score=0,
            wellbeing_index=0,
            predicted_outcomes={}
        )


    log_dicts = []

    for log in logs:

        log_dicts.append({
            "study_hours": log.study_hours,
            "sleep_hours": log.sleep_hours,
            "exercise_minutes": log.exercise_minutes,
            "screen_time": log.screen_time_hours,
            "skill_practice": log.skill_practice_hours,
            "mood_score": log.mood_score,
            "stress_level": log.stress_level,
            "goal_completion": log.goal_completion,
            "tasks_completed": log.tasks_completed,
            "gpa_score": log.gpa_score or 7.0,
        })


    consistency = DataProcessor.calculate_consistency_score(log_dicts)
    productivity = DataProcessor.calculate_productivity_index(log_dicts)
    wellbeing = DataProcessor.calculate_wellbeing_index(log_dicts)


    trends = {}

    metrics = [
        "study_hours",
        "sleep_hours",
        "mood_score",
        "stress_level",
        "goal_completion",
    ]

    for m in metrics:

        trends[m] = DataProcessor.calculate_trends(
            log_dicts, m, period_days
        )


    avg = {

        "study_hours":
            sum(l.study_hours for l in logs) / len(logs),

        "sleep_hours":
            sum(l.sleep_hours for l in logs) / len(logs),

        "exercise_minutes":
            sum(l.exercise_minutes for l in logs) / len(logs),

        "screen_time_hours":
            sum(l.screen_time_hours for l in logs) / len(logs),

        "mood_score":
            sum(l.mood_score for l in logs) / len(logs),

        "stress_level":
            sum(l.stress_level for l in logs) / len(logs),

        "goal_completion":
            sum(l.goal_completion for l in logs) / len(logs),

        "tasks_completed":
            sum(l.tasks_completed for l in logs) / len(logs),
    }


    # AI Predictions
    predicted = {}

    try:

        preds = behavioral_model.predict_future(
            log_dicts, days=30
        )

        last = preds["predictions"][-1]

        predicted = {
            "gpa": round(last[9], 2),
            "stress": round(last[6], 2),
            "mood": round(last[5], 2),
        }

    except Exception:

        predicted = {
            "gpa": 7.0,
            "stress": 5.0,
            "mood": 5.0,
        }


    return AnalyticsSummary(
        user_id=user.id,
        period_days=period_days,
        average_metrics=avg,
        trends=trends,
        productivity_score=round(productivity, 2),
        consistency_score=round(consistency, 2),
        wellbeing_index=round(wellbeing, 2),
        predicted_outcomes=predicted,
    )


# =====================================================
# Trends
# =====================================================

@router.get("/trends/{metric}", response_model=TrendData)
async def get_trend_data(
    metric: str,
    period_days: int = 30,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    user = current_user

    valid = [
        "study_hours",
        "sleep_hours",
        "exercise_minutes",
        "screen_time_hours",
        "mood_score",
        "stress_level",
        "goal_completion",
        "tasks_completed",
    ]

    if metric not in valid:

        raise HTTPException(
            status_code=400,
            detail=f"Invalid metric: {metric}"
        )


    start_date = date.today() - timedelta(days=period_days)

    logs = (
        db.query(DailyLog)
        .filter(
            DailyLog.user_id == user.id,
            DailyLog.date >= start_date
        )
        .order_by(asc(DailyLog.date))
        .all()
    )


    if not logs:

        return TrendData(
            metric=metric,
            dates=[],
            values=[],
            trend_direction="stable",
            trend_strength=0,
        )


    dates = [l.date for l in logs]

    values = [getattr(l, metric) for l in logs]


    trend = DataProcessor.calculate_trends(
        [{metric: v} for v in values],
        metric,
        period_days,
    )


    return TrendData(
        metric=metric,
        dates=dates,
        values=values,
        trend_direction=trend["direction"],
        trend_strength=trend["strength"],
    )


# =====================================================
# Productivity
# =====================================================

@router.get("/productivity")
async def get_productivity_metrics(
    period_days: int = 30,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    user = current_user

    start_date = date.today() - timedelta(days=period_days)

    logs = (
        db.query(DailyLog)
        .filter(
            DailyLog.user_id == user.id,
            DailyLog.date >= start_date
        )
        .all()
    )


    if not logs:
        return {"productivity": 0}


    log_dicts = []

    for l in logs:

        log_dicts.append({
            "study_hours": l.study_hours,
            "sleep_hours": l.sleep_hours,
            "exercise_minutes": l.exercise_minutes,
            "screen_time": l.screen_time_hours,
            "skill_practice": l.skill_practice_hours,
            "mood_score": l.mood_score,
            "stress_level": l.stress_level,
            "goal_completion": l.goal_completion,
            "tasks_completed": l.tasks_completed,
            "gpa_score": l.gpa_score or 7.0,
        })


    productivity = DataProcessor.calculate_productivity_index(log_dicts)
    consistency = DataProcessor.calculate_consistency_score(log_dicts)
    wellbeing = DataProcessor.calculate_wellbeing_index(log_dicts)


    return {
        "productivity": round(productivity, 2),
        "consistency": round(consistency, 2),
        "wellbeing": round(wellbeing, 2),
        "composite": round(
            (productivity + consistency + wellbeing) / 3, 2
        ),
        "recommendations":
            _generate_productivity_recommendations(log_dicts),
    }


# =====================================================
# Risk Assessment
# =====================================================

@router.get("/risk-assessment")
async def get_risk_assessment(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    user = current_user

    logs = (
        db.query(DailyLog)
        .filter(DailyLog.user_id == user.id)
        .order_by(desc(DailyLog.date))
        .limit(14)
        .all()
    )


    if not logs:
        return {
            "risk_level": "unknown",
            "score": 0,
            "factors": []
        }


    risk = 0
    factors = []


    avg_sleep = sum(l.sleep_hours for l in logs) / len(logs)

    if avg_sleep < 6:
        risk += 25
        factors.append("Severe sleep deprivation")

    elif avg_sleep < 7:
        risk += 10
        factors.append("Low sleep")


    avg_stress = sum(l.stress_level for l in logs) / len(logs)

    if avg_stress > 8:
        risk += 25
        factors.append("Chronic stress")

    elif avg_stress > 6:
        risk += 10
        factors.append("High stress")


    avg_ex = sum(l.exercise_minutes for l in logs) / len(logs)

    if avg_ex < 15:
        risk += 10
        factors.append("Low physical activity")


    avg_mood = sum(l.mood_score for l in logs) / len(logs)

    if avg_mood < 4:
        risk += 20
        factors.append("Poor mental health")


    avg_study = sum(l.study_hours for l in logs) / len(logs)

    if avg_study > 12:
        risk += 15
        factors.append("Burnout risk")


    if risk >= 50:
        level = "high"
    elif risk >= 25:
        level = "medium"
    else:
        level = "low"


    return {
        "risk_score": risk,
        "risk_level": level,
        "risk_factors": factors,
    }


# =====================================================
# Recommendation Engines
# =====================================================

def _generate_productivity_recommendations(
    logs: List[Dict]
) -> List[str]:

    rec = []

    avg_study = np.mean([l["study_hours"] for l in logs])
    avg_sleep = np.mean([l["sleep_hours"] for l in logs])

    if avg_study < 2:
        rec.append("Increase daily focused study time")

    if avg_sleep < 7:
        rec.append("Improve sleep routine")

    if not rec:
        rec.append("Maintain current habits")

    return rec


def _generate_wellbeing_recommendations(
    sleep: float,
    exercise: float,
    mood: float,
    stress: float,
) -> List[str]:

    rec = []

    if sleep < 7:
        rec.append("Aim for 7-8 hours of sleep")

    if exercise < 30:
        rec.append("Add daily physical activity")

    if stress > 6:
        rec.append("Practice stress management")

    if mood < 5:
        rec.append("Engage in social/relaxing activities")

    return rec or ["Wellbeing is balanced"]


def _generate_performance_recommendations(
    study: float,
    tasks: float,
    gpa: float,
) -> List[str]:

    rec = []

    if study < 3:
        rec.append("Increase deep work sessions")

    if tasks < 5:
        rec.append("Improve daily task planning")

    if gpa < 7:
        rec.append("Revise core subjects")

    return rec or ["Performance is stable"]