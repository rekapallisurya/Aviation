"""
Demand Forecasting Module — Prophet + XGBoost ensemble.
Supports passenger demand, cargo volume, and load factor prediction.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional
import json


class DemandForecaster:
    """
    Time-series demand forecasting using Prophet for trend/seasonality
    and XGBoost for feature-based predictions.
    """

    def __init__(self):
        self._prophet_model = None
        self._xgb_model = None
        self._is_fitted = False

    def train_prophet(self, df: pd.DataFrame, metric_col: str = "passenger_count"):
        """
        Train Prophet model on historical data.
        
        Args:
            df: DataFrame with columns ['ds' (date), 'y' (metric value)]
            metric_col: Name of the metric being forecasted
        """
        from prophet import Prophet

        # Prepare data for Prophet (requires 'ds' and 'y' columns)
        prophet_df = df.rename(columns={"date": "ds", metric_col: "y"})
        prophet_df = prophet_df[["ds", "y"]].dropna()

        model = Prophet(
            changepoint_prior_scale=0.05,
            seasonality_prior_scale=10,
            yearly_seasonality=True,
            weekly_seasonality=True,
            daily_seasonality=False,
        )
        
        # Add custom regressors if available
        if "fuel_price" in df.columns:
            prophet_df["fuel_price"] = df["fuel_price"]
            model.add_regressor("fuel_price")
        
        model.fit(prophet_df)
        self._prophet_model = model
        self._is_fitted = True
        return self

    def train_xgboost(self, df: pd.DataFrame, target_col: str = "passenger_count"):
        """
        Train XGBoost model with engineered features.
        """
        from xgboost import XGBRegressor

        features_df = self._engineer_features(df)
        feature_cols = [c for c in features_df.columns if c != target_col and c != "date"]

        X = features_df[feature_cols].fillna(0)
        y = features_df[target_col].fillna(0)

        model = XGBRegressor(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
        )
        model.fit(X, y)
        self._xgb_model = model
        self._xgb_features = feature_cols
        return self

    def predict(self, periods: int = 30, confidence: float = 0.95) -> list[dict]:
        """Generate forecasts for the specified number of periods."""
        if not self._is_fitted:
            raise ValueError("Model not trained. Call train_prophet() first.")

        future = self._prophet_model.make_future_dataframe(periods=periods, freq="D")
        forecast = self._prophet_model.predict(future)

        predictions = []
        for _, row in forecast.tail(periods).iterrows():
            predictions.append({
                "date": row["ds"].strftime("%Y-%m-%d"),
                "value": round(float(row["yhat"]), 2),
                "lower_bound": round(float(row["yhat_lower"]), 2),
                "upper_bound": round(float(row["yhat_upper"]), 2),
                "trend": round(float(row["trend"]), 2),
            })

        return predictions

    def _engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create time-series features for XGBoost."""
        df = df.copy()
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
            df["day_of_week"] = df["date"].dt.dayofweek
            df["month"] = df["date"].dt.month
            df["quarter"] = df["date"].dt.quarter
            df["day_of_year"] = df["date"].dt.dayofyear
            df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

            # Lag features
            for lag in [7, 14, 30, 90]:
                if len(df) > lag:
                    df[f"lag_{lag}"] = df.iloc[:, 1].shift(lag)

            # Rolling features
            for window in [7, 30]:
                if len(df) > window:
                    df[f"rolling_mean_{window}"] = df.iloc[:, 1].rolling(window).mean()
                    df[f"rolling_std_{window}"] = df.iloc[:, 1].rolling(window).std()

        return df.dropna()

    def evaluate(self, df: pd.DataFrame, test_size: int = 30) -> dict:
        """Evaluate model accuracy with train/test split."""
        from sklearn.metrics import mean_absolute_error, mean_squared_error

        train = df.iloc[:-test_size]
        test = df.iloc[-test_size:]

        self.train_prophet(train)
        predictions = self.predict(periods=test_size)
        pred_values = [p["value"] for p in predictions]
        actual_values = test.iloc[:, 1].values[:len(pred_values)]

        mae = mean_absolute_error(actual_values, pred_values)
        rmse = np.sqrt(mean_squared_error(actual_values, pred_values))
        mape = np.mean(np.abs((actual_values - pred_values) / (actual_values + 1e-10))) * 100

        return {
            "mae": round(mae, 2),
            "rmse": round(rmse, 2),
            "mape": round(mape, 2),
            "test_size": test_size,
        }
