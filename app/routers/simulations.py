"""
Simulation Engine Router
RealitySense AI - Production Ready
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List
import json
from datetime import datetime

from app.models.database import get_db, DailyLog, Simulation
from app.models.schemas import (
    SimulationInput,
    SimulationResult,
    SimulationHistory,
    SimulationList,
)
from app.routers.users import get_current_user
from app.services.simulation_engine import SimulationEngine


router = APIRouter(prefix="/simulations", tags=["Simulations"])

simulation_engine = SimulationEngine()


# =====================================================
# Run Simulation
# =====================================================

@router.post("/run", response_model=SimulationResult)
async def run_simulation(
    input_data: SimulationInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    # Fetch last 90 days logs
    logs = (
        db.query(DailyLog)
        .filter(DailyLog.user_id == current_user.id)
        .order_by(desc(DailyLog.date))
        .limit(90)
        .all()
    )


    # Fallback if insufficient data
    if not logs or len(logs) < 7:

        logs = []

        for _ in range(14):

            logs.append(
                DailyLog(
                    user_id=current_user.id,
                    study_hours=2,
                    sleep_hours=7,
                    exercise_minutes=15,
                    screen_time_hours=5,
                    skill_practice_hours=1,
                    mood_score=6,
                    stress_level=5,
                    goal_completion=50,
                    tasks_completed=4,
                    gpa_score=7.0,
                )
            )


    # Convert to dict
    log_data = []

    for l in logs:

        log_data.append({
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


    # Run AI Engine
    try:

        result = simulation_engine.run_simulation(
            log_data,
            input_data
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Simulation failed: {str(e)}"
        )


    # Store in DB
    db_sim = Simulation(

        user_id=current_user.id,

        simulation_type=input_data.simulation_type.value,

        scenario_description=input_data.scenario_description,

        time_horizon_days=input_data.time_horizon_days,

        input_parameters=input_data.model_dump(),

        results=result.get("predictions"),

        probability_distribution=result.get("probability_distribution"),

        model_confidence=result.get("model_confidence", 0.7),

        risk_score=result.get("risk_score", 0.5),
    )


    db.add(db_sim)
    db.commit()
    db.refresh(db_sim)


    # Attach ID
    result["simulation_id"] = db_sim.id


    return SimulationResult(**result)


# =====================================================
# Simulation History
# =====================================================

@router.get("/", response_model=SimulationList)
async def get_simulation_history(
    limit: int = 20,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    limit = min(limit, 100)

    sims = (
        db.query(Simulation)
        .filter(Simulation.user_id == current_user.id)
        .order_by(desc(Simulation.created_at))
        .limit(limit)
        .all()
    )

    return SimulationList(
        total=len(sims),
        simulations=sims
    )


# =====================================================
# Get Simulation By ID
# =====================================================

@router.get("/{simulation_id}", response_model=SimulationResult)
async def get_simulation(
    simulation_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    sim = db.query(Simulation).filter(
        Simulation.id == simulation_id,
        Simulation.user_id == current_user.id
    ).first()


    if not sim:

        raise HTTPException(
            status_code=404,
            detail="Simulation not found"
        )


    # Rebuild result
    result = {
        "simulation_id": sim.id,
        "simulation_type": sim.simulation_type,
        "scenario_description": sim.scenario_description,
        "time_horizon_days": sim.time_horizon_days,

        "primary_prediction":
            sim.results[-1][0]
            if sim.results else 0,

        "prediction_unit": "score",

        "confidence_interval": (0.0, 1.0),

        "probability_distribution":
            sim.probability_distribution or {},

        "risk_score": sim.risk_score,

        "risk_level":
            "high" if sim.risk_score > 0.6
            else "medium" if sim.risk_score > 0.3
            else "low",

        "risk_factors": [],

        "recommendations": [],

        "model_confidence": sim.model_confidence,

        "model_caveats": [
            "Predictions are probabilistic",
            "Based on limited data"
        ],
    }


    return SimulationResult(**result)


# =====================================================
# Delete Simulation
# =====================================================

@router.delete("/{simulation_id}")
async def delete_simulation(
    simulation_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    sim = db.query(Simulation).filter(
        Simulation.id == simulation_id,
        Simulation.user_id == current_user.id
    ).first()


    if not sim:

        raise HTTPException(
            status_code=404,
            detail="Simulation not found"
        )


    db.delete(sim)
    db.commit()

    return {
        "message": "Simulation deleted successfully"
    }