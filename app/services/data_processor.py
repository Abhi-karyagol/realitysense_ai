"""
Data Processing and Feature Engineering Service
Handles all data preprocessing and analytics calculations
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, date, timedelta


class DataProcessor:
    """Handles data preprocessing and feature engineering for behavioral analysis"""
    
    # Feature configuration
    FEATURE_NAMES = [
        'study_hours', 'sleep_hours', 'exercise_minutes', 
        'screen_time', 'skill_practice', 'mood_score', 
        'stress_level', 'goal_completion', 'tasks_completed', 'gpa_score'
    ]
    
    FEATURE_RANGES = {
        'study_hours': (0, 16),
        'sleep_hours': (0, 24),
        'exercise_minutes': (0, 180),
        'screen_time': (0, 24),
        'skill_practice': (0, 16),
        'mood_score': (1, 10),
        'stress_level': (1, 10),
        'goal_completion': (0, 100),
        'tasks_completed': (0, 50),
        'gpa_score': (0, 10)
    }
    
    @staticmethod
    def logs_to_dataframe(logs: List[Dict]) -> pd.DataFrame:
        """Convert database logs to pandas DataFrame"""
        if not logs:
            return pd.DataFrame()
        
        df = pd.DataFrame(logs)
        
        # Ensure date is datetime
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date')
        
        return df
    
    @staticmethod
    def logs_to_array(logs: List[Dict]) -> np.ndarray:
        """Convert logs to numpy array for ML processing"""
        if not logs:
            return np.array([])
        
        data = []
        for log in logs:
            row = []
            for feature in DataProcessor.FEATURE_NAMES:
                value = log.get(feature, 0 if feature != 'sleep_hours' else 7)
                if feature == 'gpa_score' and (value is None or value == 0):
                    value = 7.0
                row.append(float(value))
            data.append(row)
        
        return np.array(data)
    
    @staticmethod
    def normalize_features(data: np.ndarray) -> Tuple[np.ndarray, Dict]:
        """Normalize features using min-max scaling"""
        normalized = np.zeros_like(data)
        scaler_params = {}
        
        for i, feature in enumerate(DataProcessor.FEATURE_NAMES):
            min_val, max_val = DataProcessor.FEATURE_RANGES[feature]
            normalized[:, i] = (data[:, i] - min_val) / (max_val - min_val + 1e-8)
            scaler_params[feature] = {'min': min_val, 'max': max_val}
        
        return normalized, scaler_params
    
    @staticmethod
    def denormalize_features(data: np.ndarray, scaler_params: Dict) -> np.ndarray:
        """Convert normalized data back to original scale"""
        denormalized = np.zeros_like(data)
        
        for i, feature in enumerate(DataProcessor.FEATURE_NAMES):
            params = scaler_params[feature]
            denormalized[:, i] = data[:, i] * (params['max'] - params['min']) + params['min']
        
        return denormalized
    
    @staticmethod
    def calculate_consistency_score(logs: List[Dict]) -> float:
        """
        Calculate consistency score (0-100) based on habit regularity.
        Lower standard deviation = higher consistency.
        """
        if len(logs) < 3:
            return 50.0
        
        df = DataProcessor.logs_to_dataframe(logs)
        
        # Key metrics for consistency
        metrics = ['study_hours', 'sleep_hours', 'exercise_minutes', 'goal_completion']
        consistency_scores = []
        
        for metric in metrics:
            if metric in df.columns:
                values = df[metric].dropna()
                if len(values) > 1:
                    mean_val = np.mean(values)
                    std_val = np.std(values)
                    
                    if mean_val > 0:
                        # Coefficient of variation
                        cv = std_val / (mean_val + 0.1)
                        score = max(0, min(100, 100 - cv * 50))
                        consistency_scores.append(score)
        
        return np.mean(consistency_scores) if consistency_scores else 50.0
    
    @staticmethod
    def calculate_productivity_index(logs: List[Dict]) -> float:
        """
        Calculate productivity index combining multiple weighted factors.
        Scale: 0-10
        """
        if len(logs) < 1:
            return 0.0
        
        df = DataProcessor.logs_to_dataframe(logs)
        
        # Weights for different factors
        weights = {
            'study': 0.25,
            'tasks': 0.25,
            'goals': 0.30,
            'quality': 0.20
        }
        
        scores = []
        
        # Study efficiency (tasks per hour)
        if 'study_hours' in df.columns and 'tasks_completed' in df.columns:
            study_hours = df['study_hours'].mean()
            tasks = df['tasks_completed'].mean()
            if study_hours > 0:
                efficiency = min(10, (tasks / study_hours) * 3)
                scores.append(efficiency * weights['study'])
        
        # Task completion rate
        if 'tasks_completed' in df.columns:
            avg_tasks = df['tasks_completed'].mean()
            task_score = min(10, avg_tasks / 2)
            scores.append(task_score * weights['tasks'])
        
        # Goal completion
        if 'goal_completion' in df.columns:
            goal_score = df['goal_completion'].mean() / 10
            scores.append(goal_score * weights['goals'])
        
        # Work quality
        if 'work_quality' in df.columns:
            quality = df['work_quality'].dropna().mean()
            if not pd.isna(quality):
                scores.append(quality * weights['quality'])
        
        return min(10, np.sum(scores)) if scores else 5.0
    
    @staticmethod
    def calculate_wellbeing_index(logs: List[Dict]) -> float:
        """
        Calculate overall wellbeing index (0-100).
        Combines sleep, exercise, mood, and stress factors.
        """
        if len(logs) < 1:
            return 50.0
        
        df = DataProcessor.logs_to_dataframe(logs)
        
        wellbeing = 0
        
        # Sleep contribution (optimal: 7-9 hours) - max 30 points
        if 'sleep_hours' in df.columns:
            sleep = df['sleep_hours'].mean()
            if 7 <= sleep <= 9:
                wellbeing += 30
            elif 6 <= sleep < 7:
                wellbeing += 20
            elif 9 < sleep <= 10:
                wellbeing += 20
            else:
                wellbeing += max(0, 15 - abs(sleep - 8) * 5)
        
        # Exercise contribution - max 25 points
        if 'exercise_minutes' in df.columns:
            exercise = df['exercise_minutes'].mean()
            if exercise >= 30:
                wellbeing += 25
            elif exercise >= 20:
                wellbeing += 20
            elif exercise >= 15:
                wellbeing += 15
            elif exercise > 0:
                wellbeing += 5
        
        # Mood contribution - max 30 points
        if 'mood_score' in df.columns:
            mood = df['mood_score'].mean()
            wellbeing += mood * 3
        
        # Stress contribution (lower is better) - max 15 points
        if 'stress_level' in df.columns:
            stress = df['stress_level'].mean()
            wellbeing += max(0, (10 - stress) * 1.5)
        
        return min(100, wellbeing)
    
    @staticmethod
    def calculate_trends(logs: List[Dict], metric: str, days: int = 30) -> Dict:
        """
        Calculate trend direction and strength for a specific metric.
        Uses linear regression to determine trend.
        """
        if len(logs) < 7:
            return {
                'direction': 'stable',
                'strength': 0.0,
                'change_percent': 0,
                'current_value': 0,
                'average_value': 0
            }
        
        df = DataProcessor.logs_to_dataframe(logs)
        df = df.tail(days)
        
        if metric not in df.columns:
            return {
                'direction': 'stable',
                'strength': 0.0,
                'change_percent': 0,
                'current_value': 0,
                'average_value': 0
            }
        
        values = df[metric].dropna().values
        if len(values) < 2:
            return {
                'direction': 'stable',
                'strength': 0.0,
                'change_percent': 0,
                'current_value': float(values[-1]) if len(values) > 0 else 0,
                'average_value': float(np.mean(values)) if len(values) > 0 else 0
            }
        
        # Linear regression for trend
        x = np.arange(len(values))
        try:
            slope, intercept = np.polyfit(x, values, 1)
        except:
            slope = 0
        
        # Calculate trend strength (R-squared)
        mean_val = np.mean(values)
        total_variance = np.sum((values - mean_val) ** 2)
        
        if total_variance > 0 and len(values) > 1:
            predicted = slope * x + intercept
            ss_res = np.sum((values - predicted) ** 2)
            r_squared = 1 - (ss_res / total_variance)
            strength = max(0, min(1, r_squared))
        else:
            strength = 0.0
        
        # Determine direction
        if abs(slope) < 0.001 * mean_val:
            direction = 'stable'
        elif slope > 0:
            direction = 'increasing'
        else:
            direction = 'decreasing'
        
        # Calculate percentage change
        if mean_val != 0 and len(values) > 1:
            change_percent = (slope * (len(values) - 1)) / mean_val * 100
        else:
            change_percent = 0
        
        return {
            'direction': direction,
            'strength': strength,
            'change_percent': change_percent,
            'current_value': float(values[-1]) if len(values) > 0 else 0,
            'average_value': float(mean_val)
        }
    
    @staticmethod
    def calculate_risk_score(logs: List[Dict]) -> Dict:
        """
        Calculate overall risk score based on behavioral patterns.
        Returns dict with risk level, score, and factors.
        """
        if len(logs) < 3:
            return {
                'risk_score': 0.5,
                'risk_level': 'unknown',
                'risk_factors': []
            }
        
        df = DataProcessor.logs_to_dataframe(logs)
        risk_factors = []
        risk_score = 0
        
        # Check sleep deprivation
        if 'sleep_hours' in df.columns:
            avg_sleep = df['sleep_hours'].mean()
            if avg_sleep < 5:
                risk_factors.append('Severe sleep deprivation')
                risk_score += 30
            elif avg_sleep < 6:
                risk_factors.append('Chronic sleep deprivation')
                risk_score += 20
            elif avg_sleep < 7:
                risk_factors.append('Insufficient sleep')
                risk_score += 10
        
        # Check high stress
        if 'stress_level' in df.columns:
            avg_stress = df['stress_level'].mean()
            if avg_stress >= 8:
                risk_factors.append('Critical stress levels')
                risk_score += 25
            elif avg_stress >= 7:
                risk_factors.append('High stress')
                risk_score += 15
            elif avg_stress >= 6:
                risk_factors.append('Elevated stress')
                risk_score += 5
        
        # Check poor mood
        if 'mood_score' in df.columns:
            avg_mood = df['mood_score'].mean()
            if avg_mood <= 3:
                risk_factors.append('Critical mental wellbeing')
                risk_score += 20
            elif avg_mood <= 4:
                risk_factors.append('Poor mental wellbeing')
                risk_score += 10
        
        # Check lack of exercise
        if 'exercise_minutes' in df.columns:
            avg_exercise = df['exercise_minutes'].mean()
            if avg_exercise < 10:
                risk_factors.append('Sedentary lifestyle')
                risk_score += 10
        
        # Check overwork
        if 'study_hours' in df.columns:
            avg_study = df['study_hours'].mean()
            if avg_study > 14:
                risk_factors.append('Risk of burnout (overworking)')
                risk_score += 15
            elif avg_study > 12:
                risk_factors.append('High workload')
                risk_score += 5
        
        # Check poor goal completion
        if 'goal_completion' in df.columns:
            avg_goals = df['goal_completion'].mean()
            if avg_goals < 30:
                risk_factors.append('Poor goal achievement')
                risk_score += 10
        
        # Normalize risk score
        risk_score = min(100, risk_score)
        
        # Determine risk level
        if risk_score >= 70:
            risk_level = 'critical'
        elif risk_score >= 50:
            risk_level = 'high'
        elif risk_score >= 30:
            risk_level = 'medium'
        elif risk_score >= 10:
            risk_level = 'low'
        else:
            risk_level = 'minimal'
        
        return {
            'risk_score': risk_score / 100,
            'risk_level': risk_level,
            'risk_factors': risk_factors
        }
    
    @staticmethod
    def calculate_skill_velocity(logs: List[Dict]) -> float:
        """
        Calculate skill development velocity.
        Based on skill practice hours and goal completion.
        """
        if len(logs) < 7:
            return 0.0
        
        df = DataProcessor.logs_to_dataframe(logs)
        
        if 'skill_practice_hours' not in df.columns:
            return 0.0
        
        # Calculate weekly skill practice
        practice_hours = df['skill_practice_hours'].sum()
        weeks = len(logs) / 7
        
        if weeks > 0:
            weekly_practice = practice_hours / weeks
            # Good practice: 5+ hours per week
            velocity = min(10, weekly_practice / 0.5)
        else:
            velocity = 0.0
        
        return velocity
    
    @staticmethod
    def create_sequences(data: np.ndarray, seq_length: int = 30) -> Tuple[np.ndarray, np.ndarray]:
        """
        Create sequences for LSTM training.
        Returns (input_sequences, target_values)
        """
        sequences = []
        targets = []
        
        for i in range(len(data) - seq_length):
            sequences.append(data[i:i+seq_length])
            targets.append(data[i+seq_length])
        
        return np.array(sequences), np.array(targets)
    
    @staticmethod
    def get_feature_importance(logs: List[Dict], target_metric: str = 'gpa_score') -> Dict:
        """
        Calculate feature importance using correlation analysis.
        """
        if len(logs) < 10:
            return {}
        
        df = DataProcessor.logs_to_dataframe(logs)
        
        if target_metric not in df.columns:
            return {}
        
        # Calculate correlations
        correlations = {}
        target_values = df[target_metric].values
        
        for feature in DataProcessor.FEATURE_NAMES:
            if feature in df.columns and feature != target_metric:
                feature_values = df[feature].values
                mask = ~(np.isnan(feature_values) | np.isnan(target_values))
                if mask.sum() > 5:
                    corr = np.corrcoef(feature_values[mask], target_values[mask])[0, 1]
                    if not np.isnan(corr):
                        correlations[feature] = float(corr)
        
        # Sort by absolute correlation
        sorted_corr = sorted(correlations.items(), key=lambda x: abs(x[1]), reverse=True)
        
        return dict(sorted_corr)
    
    @staticmethod
    def calculate_performance_score(logs: List[Dict]) -> float:
        """
        Calculate overall performance score combining academic/productivity metrics.
        """
        if len(logs) < 1:
            return 0.0
        
        df = DataProcessor.logs_to_dataframe(logs)
        
        # Weighted components
        score = 0
        
        # GPA contribution (40%)
        if 'gpa_score' in df.columns:
            gpa = df['gpa_score'].dropna().mean()
            if not pd.isna(gpa):
                score += (gpa / 10) * 40
        
        # Study hours contribution (25%)
        if 'study_hours' in df.columns:
            study = df['study_hours'].mean()
            score += min(25, (study / 8) * 25)
        
        # Goal completion contribution (20%)
        if 'goal_completion' in df.columns:
            goals = df['goal_completion'].mean()
            score += (goals / 100) * 20
        
        # Task completion contribution (15%)
        if 'tasks_completed' in df.columns:
            tasks = df['tasks_completed'].mean()
            score += min(15, (tasks / 10) * 15)
        
        return min(100, score)