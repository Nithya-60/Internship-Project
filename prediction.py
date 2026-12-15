# prediction.py
# Machine Learning prediction module for the Supply Chain Digital Twin.
# Handles delay prediction, demand forecasting, inventory optimization,
# supplier risk scoring, and AI recommendation generation.

import pandas as pd
import numpy as np
import pickle
import joblib
from datetime import datetime, timedelta, date
from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path
import logging

from config import (
    MODELS_DIR, FEATURES_FOR_DELAY, CATEGORICAL_FEATURES,
    DELAY_MODEL_FILE, DEMAND_MODEL_FILE, SUPPLIER_RISK_MODEL_FILE,
    logger
)
from schemas import (
    PredictionRequest, PredictionResponse, DelayStatusEnum,
    ForecastRequest, ForecastResponse, ForecastPoint,
    InventoryStatusResponse, ReorderRecommendation,
    SupplierRiskScore, RiskLevelEnum,
    SimulationParameters, SimulationResult
)

# ==============================
# Model Loaders
# ==============================

def load_delay_model():
    """Load the trained Random Forest delay prediction model."""
    if DELAY_MODEL_FILE.exists():
        try:
            model_data = joblib.load(DELAY_MODEL_FILE)
            logger.info("Delay model loaded successfully.")
            return model_data
        except Exception as e:
            logger.error(f"Error loading delay model: {e}")
            return None
    else:
        logger.warning("Delay model file not found. Returning None.")
        return None

def load_demand_model():
    """Load the trained XGBoost demand forecasting model."""
    if DEMAND_MODEL_FILE.exists():
        try:
            model = joblib.load(DEMAND_MODEL_FILE)
            logger.info("Demand model loaded successfully.")
            return model
        except Exception as e:
            logger.error(f"Error loading demand model: {e}")
            return None
    else:
        logger.warning("Demand model file not found.")
        return None

def load_supplier_risk_model():
    """Load the supplier risk scoring model."""
    if SUPPLIER_RISK_MODEL_FILE.exists():
        try:
            model = joblib.load(SUPPLIER_RISK_MODEL_FILE)
            logger.info("Supplier risk model loaded successfully.")
            return model
        except Exception as e:
            logger.error(f"Error loading supplier risk model: {e}")
            return None
    else:
        logger.warning("Supplier risk model not found.")
        return None

# ==============================
# Preprocessing Functions
# ==============================

def preprocess_features(data: Dict[str, Any]) -> pd.DataFrame:
    """Convert API request fields into the exact numeric feature matrix
    used by train_model.py. Keep this mapping in sync with its CATEGORY_MAPS.
    """
    # Pydantic may provide Enum instances; normalize them to their values.
    normalized = {
        key: (value.value if hasattr(value, "value") else value)
        for key, value in data.items()
    }

    # API schema names -> dataset/model feature names.
    field_mapping = {
        "distance_km": "Distance_km",
        "weather": "Weather",
        "traffic_level": "Traffic_Level",
        "fuel_price": "Fuel_Price",
        "driver_experience": "Driver_Experience",
        "vehicle_age": "Vehicle_Age",
        "package_weight": "Package_Weight",
        "warehouse_load": "Warehouse_Load",
        "delivery_priority": "Delivery_Priority",
    }

    category_maps = {
        "Weather": {"Clear": 0, "Rainy": 1, "Storm": 2, "Foggy": 3, "Snowy": 4},
        "Traffic_Level": {"Low": 0, "Medium": 1, "High": 2},
        "Warehouse_Load": {"Low": 0, "Medium": 1, "High": 2},
        "Delivery_Priority": {"Low": 0, "Medium": 1, "High": 2},
    }

    row = {}
    for api_name, model_name in field_mapping.items():
        if api_name not in normalized:
            raise ValueError(f"Missing prediction input: {api_name}")
        value = normalized[api_name]
        if model_name in category_maps:
            # Accept either the expected category label or an already encoded number.
            mapping = category_maps[model_name]
            if isinstance(value, str):
                if value not in mapping:
                    raise ValueError(f"Invalid {api_name}: {value}")
                value = mapping[value]
        try:
            row[model_name] = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"Invalid numeric value for {api_name}: {value}")

    # Explicitly preserve the training feature order.
    df = pd.DataFrame([[row[feature] for feature in FEATURES_FOR_DELAY]],
                      columns=FEATURES_FOR_DELAY, dtype=float)
    if not np.isfinite(df.to_numpy()).all():
        raise ValueError("Prediction inputs must be finite numeric values.")
    return df

# ==============================
# Delay Prediction
# ==============================

def predict_delay(request: PredictionRequest) -> PredictionResponse:
    """
    Predict shipment delay status using the trained model.
    """
    model_data = load_delay_model()
    if model_data is None:
        # Fallback: use a rule-based approach if model not available
        return _fallback_delay_prediction(request)
    
    model = model_data.get('model')
    feature_importances = model_data.get('feature_importances', {})
    
    # Convert request to dict and preprocess
    input_data = request.dict()
    features_df = preprocess_features(input_data)
    
    # Make prediction
    prediction_proba = model.predict_proba(features_df)[0]
    prediction = model.predict(features_df)[0]
    
    # Map prediction to enum
    delay_status = DelayStatusEnum.YES if prediction == 1 else DelayStatusEnum.NO
    confidence = prediction_proba[1] if prediction == 1 else prediction_proba[0]
    
    # Generate recommendation based on prediction and features
    recommendation = generate_recommendation(input_data, delay_status)
    
    return PredictionResponse(
        prediction=delay_status,
        confidence=float(confidence),
        feature_importance=feature_importances,
        recommendation=recommendation
    )

def _fallback_delay_prediction(request: PredictionRequest) -> PredictionResponse:
    """
    Simple rule-based fallback when model is not available.
    """
    # Logic: increase delay probability with high traffic, bad weather, long distance, low driver experience
    risk_score = 0.0
    if request.traffic_level.value == 'High':
        risk_score += 0.3
    elif request.traffic_level.value == 'Medium':
        risk_score += 0.15
    
    if request.weather.value in ['Storm', 'Rainy']:
        risk_score += 0.25
    elif request.weather.value == 'Foggy':
        risk_score += 0.15
    
    if request.distance_km > 2000:
        risk_score += 0.2
    elif request.distance_km > 1000:
        risk_score += 0.1
    
    if request.driver_experience < 5:
        risk_score += 0.2
    
    if request.delivery_priority.value == 'High':
        risk_score += 0.1
    
    # Threshold for delay
    is_delayed = risk_score > 0.4
    delay_status = DelayStatusEnum.YES if is_delayed else DelayStatusEnum.NO
    confidence = min(risk_score, 0.95) if is_delayed else max(0.05, 1 - risk_score)
    
    recommendation = generate_recommendation(request.dict(), delay_status)
    
    return PredictionResponse(
        prediction=delay_status,
        confidence=float(confidence),
        feature_importance={},  # no feature importance
        recommendation=recommendation
    )

# ==============================
# Recommendation Engine
# ==============================

def generate_recommendation(input_data: Dict, delay_status: DelayStatusEnum) -> str:
    """
    Generate actionable business recommendation based on prediction and input features.
    """
    if delay_status == DelayStatusEnum.NO:
        return "Shipment is expected to be on time. Maintain current logistics operations."
    
    # For delayed shipments, identify contributing factors
    factors = []
    recommendations = []
    
    traffic = input_data.get('traffic_level', '').lower()
    if traffic == 'high':
        factors.append("high traffic congestion")
        recommendations.append("Consider alternative routes or adjust dispatch times to avoid peak traffic.")
    
    weather = input_data.get('weather', '').lower()
    if weather in ['storm', 'rainy', 'foggy']:
        factors.append(f"{weather} weather conditions")
        recommendations.append(f"Advise drivers to take extra caution; consider weather-adaptive routing.")
    
    distance = input_data.get('distance_km', 0)
    if distance > 2000:
        factors.append("long-distance shipment (>2000 km)")
        recommendations.append("Break into multiple legs or use expedited carriers for long distances.")
    
    driver_exp = input_data.get('driver_experience', 0)
    if driver_exp < 3:
        factors.append("inexperienced driver (<3 years)")
        recommendations.append("Assign more experienced drivers for this route or provide additional training.")
    
    priority = input_data.get('delivery_priority', '').lower()
    if priority == 'high':
        factors.append("high delivery priority")
        recommendations.append("Consider air freight or dedicated vehicles for high-priority shipments.")
    
    if not factors:
        factors.append("multiple operational factors")
        recommendations.append("Perform a detailed root-cause analysis on this shipment's route.")
    
    factor_str = ", ".join(factors)
    rec_str = " " + " ".join(recommendations)
    return f"Delay expected due to {factor_str}.{rec_str}"

# ==============================
# Demand Forecasting
# ==============================

def forecast_demand(db, request: ForecastRequest) -> ForecastResponse:
    """
    Forecast future demand for a product using XGBoost model.
    If model not available, use statistical forecasting (moving average).
    """
    # Get historical demand from orders (simplified: use order items)
    from sqlalchemy import func
    from models import OrderItem, Product, Order
    
    # Get product details
    product = db.query(Product).filter(Product.id == request.product_id).first()
    if not product:
        raise ValueError(f"Product {request.product_id} not found.")
    
    # Get daily sales for the product for last 60 days
    # For demo, we'll get aggregated daily quantities from order items
    start_date = date.today() - timedelta(days=60)
    daily_sales = db.query(
        func.date(Order.order_date).label('sale_date'),
        func.sum(OrderItem.quantity).label('quantity')
    ).join(OrderItem, OrderItem.order_id == Order.id)\
     .filter(OrderItem.product_id == request.product_id)\
     .filter(Order.order_date >= start_date)\
     .group_by(func.date(Order.order_date))\
     .order_by(func.date(Order.order_date)).all()
    
    # Convert to DataFrame
    if daily_sales:
        df_hist = pd.DataFrame([{'date': d.sale_date, 'quantity': d.quantity} for d in daily_sales])
    else:
        # No history, generate synthetic
        dates = [date.today() - timedelta(days=i) for i in range(30, 0, -1)]
        quantities = np.random.poisson(lam=50, size=30).tolist()
        df_hist = pd.DataFrame({'date': dates, 'quantity': quantities})
    
    # Forecast using XGBoost model if available, else use simple moving average
    model = load_demand_model()
    if model is not None and len(df_hist) > 10:
        # Use model for forecasting
        forecast_points = _forecast_with_model(model, df_hist, request.days_ahead)
    else:
        # Fallback: moving average with trend
        forecast_points = _forecast_with_moving_average(df_hist, request.days_ahead)
    
    # Historical trend for visualization
    historical = df_hist.tail(30).to_dict('records')
    
    return ForecastResponse(
        product_id=product.id,
        product_name=product.product_name,
        forecast=forecast_points,
        historical_trend=historical
    )

def _forecast_with_model(model, df_hist, days_ahead):
    """Use XGBoost model to forecast demand (placeholder implementation)."""
    # In real scenario, model would be trained on time-series features
    # For now, we'll simulate using moving average
    return _forecast_with_moving_average(df_hist, days_ahead)

def _forecast_with_moving_average(df_hist, days_ahead):
    """Simple moving average with trend for forecasting."""
    if len(df_hist) == 0:
        # No data: return zeros
        return [ForecastPoint(
            date=date.today() + timedelta(days=i+1),
            predicted_quantity=50,
            confidence_lower=30,
            confidence_upper=70
        ) for i in range(days_ahead)]
    
    # Calculate moving average (last 7 days)
    recent = df_hist.sort_values('date').tail(7)
    avg_qty = recent['quantity'].mean() if len(recent) > 0 else 50
    
    # Simple trend: use last value as base
    last_qty = df_hist.iloc[-1]['quantity'] if len(df_hist) > 0 else avg_qty
    # Apply slight growth if trend
    if len(df_hist) >= 2:
        trend = df_hist['quantity'].diff().mean() * 0.1
    else:
        trend = 0
    
    forecast_points = []
    for i in range(days_ahead):
        pred = max(0, last_qty + trend * (i+1))
        # Add some noise for confidence intervals
        confidence_interval = pred * 0.2
        forecast_points.append(ForecastPoint(
            date=date.today() + timedelta(days=i+1),
            predicted_quantity=int(pred),
            confidence_lower=int(max(0, pred - confidence_interval)),
            confidence_upper=int(pred + confidence_interval)
        ))
    return forecast_points

# ==============================
# Inventory Optimization
# ==============================

def optimize_inventory(db, threshold: int = 5) -> List[ReorderRecommendation]:
    """
    Calculate reorder recommendations based on current stock, safety stock, and demand.
    """
    from models import Inventory, Product
    recommendations = []
    
    # Get inventory items where current stock <= reorder point
    items = db.query(Inventory, Product).join(Product).filter(
        Inventory.quantity <= Inventory.reorder_point
    ).all()
    
    for inv, prod in items:
        # Calculate recommended order quantity: (safety_stock + reorder_point) - current_stock * 1.5
        if inv.quantity <= inv.safety_stock:
            urgency = "Critical"
            rec_qty = (inv.safety_stock + inv.reorder_point) * 2 - inv.quantity
        elif inv.quantity <= inv.reorder_point:
            urgency = "High"
            rec_qty = (inv.safety_stock + inv.reorder_point) - inv.quantity
        else:
            urgency = "Medium"
            rec_qty = inv.reorder_quantity
        
        # Ensure minimum order quantity
        if rec_qty < 1:
            rec_qty = inv.reorder_quantity
        
        recommendations.append(ReorderRecommendation(
            product_id=prod.id,
            product_name=prod.product_name,
            current_stock=inv.quantity,
            recommended_order_quantity=max(1, int(rec_qty)),
            urgency=urgency
        ))
    
    return recommendations

def calculate_safety_stock(db, product_id: int, warehouse_id: int) -> int:
    """
    Calculate safety stock based on demand variability and lead time.
    Simplified: safety_stock = (max_daily_demand * lead_time) * 1.2
    """
    # Get historical demand for the product from order items
    from models import OrderItem, Order
    # For simplicity, use current inventory safety stock
    inv = db.query(Inventory).filter(
        Inventory.product_id == product_id,
        Inventory.warehouse_id == warehouse_id
    ).first()
    if inv:
        return inv.safety_stock
    return 10  # default

# ==============================
# Supplier Risk Scoring
# ==============================

def score_suppliers(db) -> List[SupplierRiskScore]:
    """
    Calculate risk scores for all suppliers.
    """
    from models import Supplier
    
    suppliers = db.query(Supplier).all()
    results = []
    
    for sup in suppliers:
        # Compute risk score based on:
        # - reliability_score (higher is better)
        # - lead_time_days (higher is risk)
        # - average_delay_hours (higher is risk)
        # - total_shipments (more data = more reliable score)
        
        # Normalize scores to 0-100 (higher = riskier)
        risk_components = [
            (1 - sup.reliability_score) * 50,  # max 50 points
            (sup.lead_time_days / 20) * 20,     # max 20 points
            (sup.average_delay_hours / 10) * 20 # max 20 points
        ]
        # adjust for low shipment count (penalize)
        if sup.total_shipments < 10:
            risk_components.append(10)  # add 10 risk points for insufficient data
        
        risk_score = min(100, sum(risk_components))
        
        # Determine risk level
        if risk_score < 30:
            risk_level = RiskLevelEnum.LOW
            rec = "Supplier performs well. Maintain relationship."
        elif risk_score < 60:
            risk_level = RiskLevelEnum.MEDIUM
            rec = "Supplier has moderate risk. Monitor performance closely."
        else:
            risk_level = RiskLevelEnum.HIGH
            rec = "High risk supplier. Consider alternative suppliers or renegotiate terms."
        
        # On-time delivery rate
        on_time_rate = 1 - (sup.average_delay_hours / 10) if sup.average_delay_hours > 0 else sup.reliability_score
        
        results.append(SupplierRiskScore(
            supplier_id=sup.id,
            supplier_name=sup.supplier_name,
            risk_score=risk_score,
            risk_level=risk_level,
            lead_time_days=sup.lead_time_days,
            average_delay_hours=sup.average_delay_hours,
            on_time_delivery_rate=round(on_time_rate, 3),
            recommendation=rec
        ))
    
    # Sort by risk score descending
    results.sort(key=lambda x: x.risk_score, reverse=True)
    return results

# ==============================
# Digital Twin Simulation
# ==============================

def run_simulation(db, params: SimulationParameters) -> SimulationResult:
    """
    Run what-if scenario simulation based on user parameters.
    """
    # Get baseline data
    from crud import get_simulation_base_data
    base = get_simulation_base_data(db)
    
    # Apply multipliers
    revenue = base['total_revenue'] * params.demand_multiplier
    # Fuel price affects cost, reducing profit
    profit = base['total_profit'] * params.demand_multiplier * (2 - params.fuel_price_multiplier) * 0.9
    # Traffic and weather affect delays
    traffic_factor = 1.0
    if params.traffic_level.value == 'High':
        traffic_factor = 1.5
    elif params.traffic_level.value == 'Low':
        traffic_factor = 0.8
    
    weather_factor = 1.0
    if params.weather.value in ['Storm', 'Rainy']:
        weather_factor = 1.4
    elif params.weather.value == 'Foggy':
        weather_factor = 1.2
    
    warehouse_factor = params.warehouse_load_multiplier
    supplier_factor = params.supplier_delay_multiplier
    vehicle_factor = 1 / params.vehicle_availability
    
    # Combined delay percentage
    base_delay = base['delay_percentage']
    delay_percentage = min(100, base_delay * traffic_factor * weather_factor * warehouse_factor * supplier_factor * vehicle_factor)
    
    # Inventory turnover: affected by demand and availability
    inventory_turnover = base['inventory_turnover'] * params.demand_multiplier * params.vehicle_availability
    
    # Generate recommendations based on simulation
    recommendations = []
    if delay_percentage > 20:
        recommendations.append("High delay percentage detected. Consider adjusting routing or increasing fleet.")
    if params.demand_multiplier > 1.2:
        recommendations.append("Increased demand. Plan for additional inventory and workforce.")
    if params.fuel_price_multiplier > 1.3:
        recommendations.append("Fuel price increase. Optimize routes to reduce fuel consumption.")
    if params.vehicle_availability < 0.8:
        recommendations.append("Low vehicle availability. Schedule maintenance or consider leasing additional vehicles.")
    if params.warehouse_load_multiplier > 1.3:
        recommendations.append("Warehouse load is high. Consider expanding capacity or using alternative storage.")
    if params.supplier_delay_multiplier > 1.2:
        recommendations.append("Supplier delays are increasing. Consider dual-sourcing or safety stock increase.")
    if not recommendations:
        recommendations.append("Operations are stable. Continue current strategy.")
    
    return SimulationResult(
        revenue=float(revenue),
        profit=float(profit),
        inventory_turnover=float(inventory_turnover),
        delay_percentage=float(delay_percentage),
        recommendations=recommendations
    )

# ==============================
# Model Training Utilities (for reference)
# ==============================

def train_delay_model(df: pd.DataFrame):
    """
    Train delay prediction model (called from train_model.py)
    This is a placeholder; actual training logic is in train_model.py
    """
    pass

# ==============================
# Initialization
# ==============================

logger.info("Prediction module initialized.")
