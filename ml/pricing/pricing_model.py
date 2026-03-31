"""
GAM-based Pricing Model for aviation fare optimization.
Uses Generalized Additive Models (pyGAM) for interpretable pricing.
"""
import pandas as pd
import numpy as np
from typing import Optional


class AviationPricingModel:
    """
    GAM-based pricing model for airline fare prediction.
    Models the relationship between price and multiple factors:
    - distance, demand, seasonality, competition, fuel costs
    """

    def __init__(self):
        self._model = None
        self._feature_names = []
        self._is_fitted = False

    def train(self, df: pd.DataFrame, target_col: str = "fare_usd"):
        """
        Train GAM pricing model.

        Expected columns:
            - distance_km, demand_index, competition_index,
            - fuel_price, days_until_departure, load_factor,
            - is_weekend, month, fare_usd (target)
        """
        from pygam import LinearGAM, s, f, l

        feature_cols = [
            "distance_km", "demand_index", "competition_index",
            "fuel_price", "days_until_departure", "load_factor",
            "is_weekend", "month",
        ]
        
        available_features = [c for c in feature_cols if c in df.columns]
        self._feature_names = available_features

        X = df[available_features].fillna(0).values
        y = df[target_col].fillna(0).values

        # Build GAM with splines for continuous and factor terms for categorical
        terms = s(0)  # distance
        for i in range(1, len(available_features)):
            col = available_features[i]
            if col in ("is_weekend", "month"):
                terms += f(i)  # factor term for categorical
            else:
                terms += s(i)  # spline for continuous

        gam = LinearGAM(terms, max_iter=200)
        gam.gridsearch(X, y, progress=False)

        self._model = gam
        self._is_fitted = True
        return self

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """Predict fare prices for given features."""
        if not self._is_fitted:
            raise ValueError("Model not trained")
        X = features[self._feature_names].fillna(0).values
        return self._model.predict(X)

    def predict_confidence(self, features: pd.DataFrame) -> dict:
        """Predict with confidence intervals."""
        if not self._is_fitted:
            raise ValueError("Model not trained")
        X = features[self._feature_names].fillna(0).values
        predictions = self._model.predict(X)
        intervals = self._model.prediction_intervals(X, width=0.95)

        return {
            "predictions": predictions.tolist(),
            "lower_95": intervals[:, 0].tolist(),
            "upper_95": intervals[:, 1].tolist(),
        }

    def feature_importance(self) -> dict:
        """Get partial dependence / feature significance."""
        if not self._is_fitted:
            raise ValueError("Model not trained")

        importance = {}
        for i, name in enumerate(self._feature_names):
            p_value = self._model.statistics_["p_values"][i]
            importance[name] = {
                "p_value": round(float(p_value), 6),
                "significant": p_value < 0.05,
            }
        return importance

    def optimal_price(
        self,
        distance_km: float,
        demand_index: float,
        competition_index: float,
        fuel_price: float,
        days_until_departure: int,
        load_factor: float,
    ) -> dict:
        """Calculate optimal price for given conditions."""
        features = pd.DataFrame([{
            "distance_km": distance_km,
            "demand_index": demand_index,
            "competition_index": competition_index,
            "fuel_price": fuel_price,
            "days_until_departure": days_until_departure,
            "load_factor": load_factor,
            "is_weekend": 0,
            "month": pd.Timestamp.now().month,
        }])

        result = self.predict_confidence(features)
        base_price = result["predictions"][0]

        # Dynamic pricing adjustments
        urgency_factor = max(0.8, 1 + (30 - days_until_departure) * 0.01)
        demand_factor = 1 + (demand_index - 50) * 0.005
        competition_factor = 1 - (competition_index - 50) * 0.003

        optimal = base_price * urgency_factor * demand_factor * competition_factor

        return {
            "base_price": round(base_price, 2),
            "optimal_price": round(optimal, 2),
            "lower_bound": round(result["lower_95"][0], 2),
            "upper_bound": round(result["upper_95"][0], 2),
            "factors": {
                "urgency": round(urgency_factor, 3),
                "demand": round(demand_factor, 3),
                "competition": round(competition_factor, 3),
            },
        }

    def evaluate(self, df: pd.DataFrame, target_col: str = "fare_usd", test_ratio: float = 0.2) -> dict:
        """Evaluate model performance."""
        from sklearn.metrics import mean_absolute_error, r2_score

        n_test = int(len(df) * test_ratio)
        train = df.iloc[:-n_test]
        test = df.iloc[-n_test:]

        self.train(train, target_col)
        predictions = self.predict(test)
        actuals = test[target_col].values

        return {
            "r2_score": round(float(r2_score(actuals, predictions)), 4),
            "mae": round(float(mean_absolute_error(actuals, predictions)), 2),
            "test_size": n_test,
            "train_size": len(train),
        }
