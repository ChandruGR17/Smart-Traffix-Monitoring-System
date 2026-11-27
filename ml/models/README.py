"""
ML Models directory - stores trained XGBoost/sklearn models

risk_model.pkl  - Main risk prediction model
                  Trained on synthetic data, auto-generated on first run
                  Features: near_miss_count, violation_count, vehicle_count,
                             avg_ttc, critical_nm_count, hour_of_day,
                             day_of_week, is_rush_hour, historical_avg_risk
"""
