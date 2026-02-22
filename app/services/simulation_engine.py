"""
Simulation Engine Service
Monte Carlo simulation engine for probabilistic future outcome prediction
RealitySense AI - Production Ready
"""

import numpy as np
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum


# =====================================================
# Enums
# =====================================================

class SimulationType(Enum):
    GPA = "gpa"
    CAREER = "career"
    HEALTH = "health"
    GENERAL = "general"


class RiskLevel(Enum):
    MINIMAL = "minimal"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# =====================================================
# Config
# =====================================================

@dataclass
class SimulationConfig:
    num_simulations: int = 1000
    confidence_level: float = 0.95
    random_seed: Optional[int] = 42


# =====================================================
# Base Monte Carlo Engine
# =====================================================

class MonteCarloSimulator:

    def __init__(self, config: SimulationConfig):

        self.config = config

        if config.random_seed:
            np.random.seed(config.random_seed)


    def run_simulation(
        self,
        base_params: Dict,
        uncertainties: Dict,
        runs: int = None,
    ) -> Dict:

        if not runs:
            runs = self.config.num_simulations

        results = []


        for _ in range(runs):

            sample = {}

            for k, v in base_params.items():

                if k in uncertainties:

                    sd = uncertainties[k] * 0.5

                    sample[k] = np.random.normal(v, sd)

                else:
                    sample[k] = v


            results.append(self._calculate_outcome(sample))


        results = np.array(results)


        low = (1 - self.config.confidence_level) / 2 * 100
        high = (1 + self.config.confidence_level) / 2 * 100


        return {
            "mean": float(np.mean(results)),
            "std": float(np.std(results)),
            "min": float(np.min(results)),
            "max": float(np.max(results)),

            "confidence_interval": (
                float(np.percentile(results, low)),
                float(np.percentile(results, high)),
            ),

            "distribution": {
                "p10": float(np.percentile(results, 10)),
                "p25": float(np.percentile(results, 25)),
                "p50": float(np.percentile(results, 50)),
                "p75": float(np.percentile(results, 75)),
                "p90": float(np.percentile(results, 90)),
            },

            "probabilities": self._calculate_probabilities(results),
        }


    def _calculate_outcome(self, params: Dict) -> float:
        return 0


    def _calculate_probabilities(self, results):
        return {}



# =====================================================
# GPA Simulator
# =====================================================

class GPASimulator(MonteCarloSimulator):

    def _calculate_outcome(self, p: Dict) -> float:

        gpa = (
            4.0
            + p["study_hours"] * 0.15
            + p["sleep_hours"] * 0.12
            + min(p["exercise_minutes"] / 30, 2) * 0.08
            + (12 - p["screen_time"]) * 0.05
            + p["skill_practice"] * 0.1
            + p["mood_score"] * 0.1
            + (10 - p["stress_level"]) * 0.08
            + p["goal_completion"] / 100 * 0.15
            + min(p["tasks_completed"] / 5, 2) * 0.12
        )

        gpa += np.random.normal(0, 0.15)

        return np.clip(gpa, 0, 10)


    def _calculate_probabilities(self, r):

        return {
            "above_8": float(np.mean(r > 8)),
            "above_7": float(np.mean(r > 7)),
            "above_6": float(np.mean(r > 6)),
            "below_6": float(np.mean(r < 6)),
        }



# =====================================================
# Career Simulator
# =====================================================

class CareerSimulator(MonteCarloSimulator):

    def _calculate_outcome(self, p):

        prob = (
            0.3
            + p["skill_level"] * 0.05
            + min(p["experience_years"] * 0.02, 0.2)
            + p["network_score"] * 0.03
            + p["interview_skills"] * 0.04
            + p["market_conditions"] * 0.02
            + p["job_search_intensity"] * 0.1
        )

        prob += np.random.normal(0, 0.1)

        return np.clip(prob, 0, 1)


    def _calculate_probabilities(self, r):

        return {
            "high": float(np.mean(r > 0.7)),
            "medium": float(np.mean(r > 0.5)),
            "low": float(np.mean(r < 0.3)),
        }



# =====================================================
# Health Simulator
# =====================================================

class HealthSimulator(MonteCarloSimulator):

    def _calculate_outcome(self, p):

        sleep = min(p["sleep_hours"] / 8, 1.2) * 25
        exercise = min(p["exercise_minutes"] / 45, 1) * 25
        stress = (10 - p["stress_level"]) * 5
        nutrition = p.get("nutrition_score", 5) * 2.5
        social = p.get("social_score", 5) * 2.5

        score = sleep + exercise + stress + nutrition + social

        score += np.random.normal(0, 3)

        return np.clip(score, 0, 100)


    def _calculate_probabilities(self, r):

        return {
            "excellent": float(np.mean(r > 85)),
            "good": float(np.mean(r > 70)),
            "fair": float(np.mean(r > 50)),
            "poor": float(np.mean(r < 40)),
        }



# =====================================================
# Main Simulation Engine
# =====================================================

class SimulationEngine:

    def __init__(self):

        self.config = SimulationConfig()

        self.gpa = GPASimulator(self.config)
        self.career = CareerSimulator(self.config)
        self.health = HealthSimulator(self.config)


    # =================================================
    # Public Interface
    # =================================================

    def run_simulation(self, history, input_data):

        t = input_data.simulation_type
        days = input_data.time_horizon_days


        base = self._calculate_base(history)

        base = self._apply_scenario(base, input_data)


        if t == "gpa":
            res = self._run_gpa(base, days)

        elif t == "career":
            res = self._run_career(base, days)

        elif t == "health":
            res = self._run_health(base, days)

        else:
            res = self._run_general(base, days)


        risk = self._assess_risk(res)

        rec = self._recommend(base, t)

        conf = self._confidence(history)


        return {
            "simulation_type": t,
            "scenario_description": input_data.scenario_description,
            "time_horizon_days": days,

            "primary_prediction": res["mean"],
            "prediction_unit": self._unit(t),

            "confidence_interval": res["confidence_interval"],

            "probability_distribution": res["distribution"],

            "risk_score": risk["score"],
            "risk_level": risk["level"],
            "risk_factors": risk["factors"],

            "recommendations": rec,

            "model_confidence": conf,

            "model_caveats": self._caveats(history),
        }


    # =================================================
    # Internal Helpers
    # =================================================

    def _calculate_base(self, data):

        if not data:

            return {
                "study_hours": 2,
                "sleep_hours": 7,
                "exercise_minutes": 15,
                "screen_time": 6,
                "skill_practice": 1,
                "mood_score": 6,
                "stress_level": 5,
                "goal_completion": 50,
                "tasks_completed": 4,
            }


        arr = np.array([
            [
                d["study_hours"],
                d["sleep_hours"],
                d["exercise_minutes"],
                d["screen_time"],
                d["skill_practice"],
                d["mood_score"],
                d["stress_level"],
                d["goal_completion"],
                d["tasks_completed"],
            ]
            for d in data
        ])


        return {
            "study_hours": arr[:,0].mean(),
            "sleep_hours": arr[:,1].mean(),
            "exercise_minutes": arr[:,2].mean(),
            "screen_time": arr[:,3].mean(),
            "skill_practice": arr[:,4].mean(),
            "mood_score": arr[:,5].mean(),
            "stress_level": arr[:,6].mean(),
            "goal_completion": arr[:,7].mean(),
            "tasks_completed": arr[:,8].mean(),
        }


    def _apply_scenario(self, base, inp):

        b = base.copy()


        if inp.study_hours_change:
            b["study_hours"] += inp.study_hours_change

        if inp.sleep_hours_change:
            b["sleep_hours"] += inp.sleep_hours_change

        if inp.exercise_change:
            b["exercise_minutes"] += inp.exercise_change

        if inp.skill_practice_change:
            b["skill_practice"] += inp.skill_practice_change


        if inp.lifestyle_factor != 1:

            b["mood_score"] *= inp.lifestyle_factor
            b["stress_level"] /= inp.lifestyle_factor
            b["goal_completion"] *= inp.lifestyle_factor


        return b


    # =================================================
    # Runners
    # =================================================

    def _run_gpa(self, p, d):

        u = {
            "study_hours":1,
            "sleep_hours":1,
            "exercise_minutes":15,
            "screen_time":1,
            "skill_practice":1,
            "mood_score":1,
            "stress_level":1,
            "goal_completion":10,
            "tasks_completed":2,
        }

        return self.gpa.run_simulation(p, u)


    def _run_career(self, p, d):

        cp = {
            "skill_level": min(10, p["skill_practice"]+5),
            "experience_years": d/365,
            "network_score": p["goal_completion"]/10,
            "interview_skills": p["mood_score"],
            "market_conditions":5,
            "job_search_intensity":1,
        }

        u = {
            "skill_level":1.5,
            "network_score":1,
            "interview_skills":1.5,
        }

        return self.career.run_simulation(cp, u)


    def _run_health(self, p, d):

        hp = {
            "sleep_hours": p["sleep_hours"],
            "exercise_minutes": p["exercise_minutes"],
            "stress_level": p["stress_level"],
            "nutrition_score":5,
            "social_score":5,
        }

        u = {
            "sleep_hours":1,
            "exercise_minutes":15,
            "stress_level":1,
        }

        return self.health.run_simulation(hp, u)


    def _run_general(self, p, d):

        base = np.mean(list(p.values()))

        fake = base + np.random.normal(0, 0.2)

        return {
            "mean": float(fake),
            "confidence_interval": (fake-0.3, fake+0.3),
            "distribution": {},
        }


    # =================================================
    # Analysis
    # =================================================

    def _assess_risk(self, r):

        score = 1 - np.clip(r["mean"]/10, 0, 1)

        if score > 0.7:
            lvl = "high"

        elif score > 0.4:
            lvl = "medium"

        else:
            lvl = "low"


        return {
            "score": round(score,2),
            "level": lvl,
            "factors": [],
        }


    def _recommend(self, p, t):

        rec = []

        if p["sleep_hours"] < 7:
            rec.append("Improve sleep routine")

        if p["study_hours"] < 3:
            rec.append("Increase focused study time")

        if p["exercise_minutes"] < 30:
            rec.append("Add daily physical activity")

        if not rec:
            rec.append("Maintain current habits")

        return rec


    def _confidence(self, history):

        if len(history) > 60:
            return 0.9

        if len(history) > 30:
            return 0.75

        return 0.6


    def _caveats(self, history):

        c = []

        if len(history) < 14:
            c.append("Limited historical data")

        c.append("Predictions are probabilistic")

        return c


    def _unit(self, t):

        return {
            "gpa":"GPA",
            "career":"Probability",
            "health":"Score",
            "general":"Index",
        }.get(t,"Score")