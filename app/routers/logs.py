"""
Daily Logs Management Router
RealitySense AI - Production Ready
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc
from typing import List
from datetime import date, datetime, timedelta

from app.models.database import get_db, DailyLog
from app.models.schemas import (
    DailyLogCreate,
    DailyLogUpdate,
    DailyLogResponse,
    DailyLogList
)
from app.routers.users import get_current_user


router = APIRouter(prefix="/logs", tags=["Logs"])


# =====================================================
# Create or Update Daily Log (Upsert)
# =====================================================

@router.post("/", response_model=DailyLogResponse)
async def create_daily_log(
    log: DailyLogCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    log_date = log.date or date.today()

    existing = db.query(DailyLog).filter(
        DailyLog.user_id == current_user.id,
        DailyLog.date == log_date
    ).first()

    if existing:

        update_data = log.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(existing, key, value)

        db.commit()
        db.refresh(existing)

        return existing

    db_log = DailyLog(
        user_id=current_user.id,
        date=log_date,
        **log.model_dump(exclude={"date"})
    )

    db.add(db_log)
    db.commit()
    db.refresh(db_log)

    return db_log


# =====================================================
# Get Logs (Filtered + Paginated)
# =====================================================

@router.get("/", response_model=DailyLogList)
async def get_logs(
    start_date: date = None,
    end_date: date = None,
    limit: int = 30,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    limit = min(limit, 100)

    query = db.query(DailyLog).filter(
        DailyLog.user_id == current_user.id
    )

    if start_date:
        query = query.filter(DailyLog.date >= start_date)

    if end_date:
        query = query.filter(DailyLog.date <= end_date)

    logs = query.order_by(desc(DailyLog.date)).limit(limit).all()

    return DailyLogList(
        total=len(logs),
        logs=logs
    )


# =====================================================
# Get Today's Log
# =====================================================

@router.get("/today", response_model=DailyLogResponse)
async def get_today_log(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    log = db.query(DailyLog).filter(
        DailyLog.user_id == current_user.id,
        DailyLog.date == date.today()
    ).first()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No log found for today"
        )

    return log


# =====================================================
# Get Recent Logs
# =====================================================

@router.get("/recent", response_model=List[DailyLogResponse])
async def get_recent_logs(
    days: int = 7,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    start_date = date.today() - timedelta(days=days)

    logs = db.query(DailyLog).filter(
        DailyLog.user_id == current_user.id,
        DailyLog.date >= start_date
    ).order_by(desc(DailyLog.date)).all()

    return logs


# =====================================================
# Get Log By ID
# =====================================================

@router.get("/{log_id}", response_model=DailyLogResponse)
async def get_log_by_id(
    log_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    log = db.query(DailyLog).filter(
        DailyLog.id == log_id,
        DailyLog.user_id == current_user.id
    ).first()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Log not found"
        )

    return log


# =====================================================
# Update Log
# =====================================================

@router.put("/{log_id}", response_model=DailyLogResponse)
async def update_log(
    log_id: int,
    log_update: DailyLogUpdate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    log = db.query(DailyLog).filter(
        DailyLog.id == log_id,
        DailyLog.user_id == current_user.id
    ).first()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Log not found"
        )

    update_data = log_update.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(log, key, value)

    db.commit()
    db.refresh(log)

    return log


# =====================================================
# Delete Log
# =====================================================

@router.delete("/{log_id}")
async def delete_log(
    log_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    log = db.query(DailyLog).filter(
        DailyLog.id == log_id,
        DailyLog.user_id == current_user.id
    ).first()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Log not found"
        )

    db.delete(log)
    db.commit()

    return {"message": "Log deleted successfully"}


# =====================================================
# Weekly Summary
# =====================================================

@router.get("/summary/weekly")
async def get_weekly_summary(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    start_date = date.today() - timedelta(days=7)

    logs = db.query(DailyLog).filter(
        DailyLog.user_id == current_user.id,
        DailyLog.date >= start_date
    ).all()

    if not logs:
        return {
            "message": "No logs for this week",
            "data": None
        }

    avg = lambda attr: round(
        sum(getattr(l, attr) for l in logs) / len(logs), 2
    )

    return {
        "period": f"{start_date} to {date.today()}",
        "days_logged": len(logs),
        "averages": {
            "study_hours": avg("study_hours"),
            "sleep_hours": avg("sleep_hours"),
            "exercise_minutes": avg("exercise_minutes"),
            "mood_score": avg("mood_score"),
            "stress_level": avg("stress_level"),
            "goal_completion": avg("goal_completion"),
        }
    }