"""
Machine Learning models for behavioral prediction
RealitySense AI - Production Ready
"""

import os
import json
import torch
import torch.nn as nn
import numpy as np
from typing import Dict, List, Tuple, Optional


# =====================================================
# Core LSTM Model
# =====================================================

class BehavioralLSTM(nn.Module):
    """
    LSTM + Attention based behavioral model
    """

    def __init__(
        self,
        input_size: int = 10,
        hidden_size: int = 64,
        num_layers: int = 2,
        dropout: float = 0.2,
    ):
        super().__init__()

        self.input_size = input_size
        self.hidden_size = hidden_size
        self.num_layers = num_layers

        # LSTM Encoder
        self.lstm = nn.LSTM(
            input_size,
            hidden_size,
            num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
        )

        # Attention Layer
        self.attention = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.Tanh(),
            nn.Linear(hidden_size // 2, 1),
            nn.Softmax(dim=1),
        )

        # Reconstruction Head
        self.reconstructor = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_size // 2, input_size),
        )

        # Outcome Prediction Head
        self.outcome_head = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_size // 2, 1),
            nn.Sigmoid(),
        )

        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.to(self.device)

    def forward(
        self,
        x: torch.Tensor,
        return_attention: bool = False,
    ):
        lstm_out, _ = self.lstm(x)

        attn = self.attention(lstm_out)

        context = torch.sum(attn * lstm_out, dim=1)

        reconstructed = self.reconstructor(context)

        outcome = self.outcome_head(context)

        if return_attention:
            return reconstructed, outcome, attn

        return reconstructed, outcome


# =====================================================
# Behavioral Model Wrapper
# =====================================================

class BehavioralModel:
    """
    High-level interface for training, prediction, saving and loading
    """

    def __init__(self, model_dir: str = "./models"):

        self.model_dir = model_dir

        os.makedirs(model_dir, exist_ok=True)

        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.model: Optional[BehavioralLSTM] = None

        self.scaler_params: Optional[Dict] = None

        self.feature_names = [
            "study_hours",
            "sleep_hours",
            "exercise_minutes",
            "screen_time",
            "skill_practice",
            "mood_score",
            "stress_level",
            "goal_completion",
            "tasks_completed",
            "gpa_score",
        ]

    # =================================================
    # Model Management
    # =================================================

    def create_model(self) -> BehavioralLSTM:

        self.model = BehavioralLSTM(
            input_size=len(self.feature_names)
        )

        return self.model

    def save_model(self, name: str = "behavioral_model"):

        if self.model is None:
            raise ValueError("Model not initialized")

        model_path = os.path.join(
            self.model_dir, f"{name}.pt"
        )

        torch.save(
            {
                "model_state": self.model.state_dict(),
                "scaler": self.scaler_params,
                "features": self.feature_names,
            },
            model_path,
        )

    def load_model(self, name: str = "behavioral_model"):

        model_path = os.path.join(
            self.model_dir, f"{name}.pt"
        )

        if not os.path.exists(model_path):
            raise FileNotFoundError("Model not found")

        checkpoint = torch.load(
            model_path, map_location=self.device
        )

        self.create_model()

        self.model.load_state_dict(
            checkpoint["model_state"]
        )

        self.scaler_params = checkpoint["scaler"]

        self.model.eval()

        return self.model


    # =================================================
    # Data Processing
    # =================================================

    def prepare_data(self, logs: List[Dict]) -> np.ndarray:

        if not logs:
            raise ValueError("No logs provided")

        data = []

        for log in logs:

            row = []

            for f in self.feature_names:

                val = log.get(f, 0)

                if f == "sleep_hours":
                    val = val or 7

                if f == "gpa_score" and val is None:
                    val = 7.0

                row.append(float(val))

            data.append(row)

        data = np.array(data)

        # Clipping (Safety)
        data[:, 0] = np.clip(data[:, 0], 0, 16)
        data[:, 1] = np.clip(data[:, 1], 0, 24)
        data[:, 2] = np.clip(data[:, 2], 0, 180)
        data[:, 3] = np.clip(data[:, 3], 0, 24)
        data[:, 4] = np.clip(data[:, 4], 0, 16)
        data[:, 5] = np.clip(data[:, 5], 1, 10)
        data[:, 6] = np.clip(data[:, 6], 1, 10)

        return data


    def normalize_data(
        self, data: np.ndarray
    ) -> Tuple[np.ndarray, Dict]:

        self.scaler_params = {}

        normalized = np.zeros_like(data)

        ranges = [
            (0, 16), (0, 24), (0, 180), (0, 24), (0, 16),
            (1, 10), (1, 10), (0, 100), (0, 50), (0, 10)
        ]

        for i, (mn, mx) in enumerate(ranges):

            normalized[:, i] = (data[:, i] - mn) / (mx - mn)

            self.scaler_params[
                self.feature_names[i]
            ] = {"min": mn, "max": mx}

        return normalized, self.scaler_params


    def denormalize(
        self, data: np.ndarray
    ) -> np.ndarray:

        if not self.scaler_params:
            return data

        out = np.zeros_like(data)

        for i, f in enumerate(self.feature_names):

            p = self.scaler_params[f]

            out[:, i] = (
                data[:, i] * (p["max"] - p["min"]) + p["min"]
            )

        return out


    # =================================================
    # Training Pipeline
    # =================================================

    def train_model(
        self,
        train_data: np.ndarray,
        epochs: int = 50,
        lr: float = 1e-3,
        batch_size: int = 32,
    ) -> Dict:

        if self.model is None:
            self.create_model()

        self.model.train()

        data, _ = self.normalize_data(train_data)

        seq_len = min(30, len(data) - 1)

        if seq_len < 5:
            return {
                "status": "error",
                "msg": "Not enough data",
            }

        X, y = [], []

        for i in range(len(data) - seq_len):
            X.append(data[i:i + seq_len])
            y.append(data[i + seq_len])

        X = torch.FloatTensor(X).to(self.device)
        y = torch.FloatTensor(y).to(self.device)

        optimizer = torch.optim.Adam(
            self.model.parameters(), lr=lr
        )

        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, patience=5, factor=0.5
        )

        criterion = nn.MSELoss()

        history = []

        # Training Loop
        for epoch in range(epochs):

            optimizer.zero_grad()

            pred, _ = self.model(X)

            loss = criterion(pred, y)

            loss.backward()

            optimizer.step()

            scheduler.step(loss)

            history.append(loss.item())

            if epoch % 5 == 0:

                print(
                    f"Epoch {epoch}/{epochs} | Loss: {loss.item():.4f}"
                )

        self.save_model()

        return {
            "status": "success",
            "final_loss": history[-1],
            "epochs": epochs,
            "history": history,
        }


    # =================================================
    # Prediction / Simulation
    # =================================================

    def predict_future(
        self,
        logs: List[Dict],
        days: int = 30,
    ) -> Dict:

        if self.model is None:
            self.load_model()

        data = self.prepare_data(logs)

        norm, _ = self.normalize_data(data)

        seq_len = min(30, len(norm))

        seq = torch.FloatTensor(
            norm[-seq_len:]
        ).unsqueeze(0).to(self.device)

        self.model.eval()

        preds = []

        with torch.no_grad():

            cur = seq.clone()

            for _ in range(days):

                out, _ = self.model(cur)

                next_step = out[:, -1, :]

                preds.append(
                    next_step.cpu().numpy()[0]
                )

                cur = torch.cat(
                    [cur[:, 1:], next_step.unsqueeze(1)],
                    dim=1,
                )

        preds = np.array(preds)

        denorm = self.denormalize(preds)

        return {
            "days": days,
            "features": self.feature_names,
            "predictions": denorm.tolist(),
        }