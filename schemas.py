# schemas.py
# Pydantic schemas for request/response validation and serialization.

from datetime import date, datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum

# ==============================
# Enums matching models
# ==============================

class WeatherEnum(str, Enum):
    CLEAR = "Clear"
    RAINY = "Rainy"
    STORM = "Storm"
    FOGGY = "Foggy"
    SNOWY = "Snowy"

class TrafficLevelEnum(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

class DeliveryPriorityEnum(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

class DelayStatusEnum(str, Enum):
    YES = "Yes"
    NO = "No"

class VehicleTypeEnum(str, Enum):
    TRUCK = "Truck"
    VAN = "Van"
    BIKE = "Bike"

class OrderStatusEnum(str, Enum):
    PENDING = "Pending"
    PROCESSING = "Processing"
    SHIPPED = "Shipped"
    DELIVERED = "Delivered"
    CANCELLED = "Cancelled"

class RiskLevelEnum(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

# ==============================
# Base response schemas
# ==============================

class ResponseBase(BaseModel):
    success: bool = True
    message: str = ""
    data: Optional[Any] = None

# ==============================
# Shipment schemas
# ==============================

class ShipmentBase(BaseModel):
    shipment_id: str
    order_date: date
    dispatch_date: date
    delivery_date: date
    origin_city: str
    destination_city: str
    distance_km: float
    vehicle_type: VehicleTypeEnum
    carrier: str
    weather: WeatherEnum
    traffic_level: TrafficLevelEnum
    fuel_price: float
    driver_experience: float
    vehicle_age: int
    package_weight: float
    warehouse_load: TrafficLevelEnum
    delivery_priority: DeliveryPriorityEnum
    expected_delivery_hours: float
    delivery_time_hours: float
    delay_hours: float = 0.0
    delay_status: DelayStatusEnum = DelayStatusEnum.NO

class ShipmentCreate(ShipmentBase):
    pass

class ShipmentUpdate(BaseModel):
    delivery_time_hours: Optional[float] = None
    delay_hours: Optional[float] = None
    delay_status: Optional[DelayStatusEnum] = None

class ShipmentResponse(ShipmentBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ==============================
# Prediction schemas
# ==============================

class PredictionRequest(BaseModel):
    distance_km: float
    weather: WeatherEnum
    traffic_level: TrafficLevelEnum
    fuel_price: float
    driver_experience: float
    vehicle_age: int
    package_weight: float
    warehouse_load: TrafficLevelEnum
    delivery_priority: DeliveryPriorityEnum

class PredictionResponse(BaseModel):
    prediction: DelayStatusEnum
    confidence: float  # 0-1 probability
    feature_importance: Dict[str, float]  # feature name -> importance
    recommendation: str

# ==============================
# Demand Forecast schemas
# ==============================

class ForecastRequest(BaseModel):
    product_id: int
    warehouse_id: Optional[int] = None
    days_ahead: int = 30  # forecast horizon in days

class ForecastPoint(BaseModel):
    date: date
    predicted_quantity: int
    confidence_lower: int
    confidence_upper: int

class ForecastResponse(BaseModel):
    product_id: int
    product_name: str
    forecast: List[ForecastPoint]
    historical_trend: List[Dict[str, Any]]  # list of {date, quantity}

# ==============================
# Inventory schemas
# ==============================

class InventoryItem(BaseModel):
    product_id: int
    product_name: str
    sku: str
    warehouse_id: int
    warehouse_name: str
    quantity: int
    safety_stock: int
    reorder_point: int
    reorder_quantity: int
    stock_value: float

class InventoryStatusResponse(BaseModel):
    items: List[InventoryItem]
    total_items: int
    total_value: float
    low_stock_alerts: List[Dict[str, Any]]

class ReorderRecommendation(BaseModel):
    product_id: int
    product_name: str
    current_stock: int
    recommended_order_quantity: int
    urgency: str  # "Critical", "High", "Medium", "Low"

# ==============================
# Supplier schemas
# ==============================

class SupplierBase(BaseModel):
    supplier_name: str
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    lead_time_days: int = 5
    reliability_score: float = 0.85

class SupplierCreate(SupplierBase):
    pass

class SupplierResponse(SupplierBase):
    id: int
    risk_level: RiskLevelEnum
    average_delay_hours: float
    total_shipments: int
    created_at: datetime

    class Config:
        from_attributes = True

class SupplierRiskScore(BaseModel):
    supplier_id: int
    supplier_name: str
    risk_score: float  # 0-100
    risk_level: RiskLevelEnum
    lead_time_days: int
    average_delay_hours: float
    on_time_delivery_rate: float
    recommendation: str

# ==============================
# Digital Twin Simulation schemas
# ==============================

class SimulationParameters(BaseModel):
    demand_multiplier: float = Field(1.0, ge=0.5, le=2.0)
    fuel_price_multiplier: float = Field(1.0, ge=0.5, le=2.0)
    traffic_level: TrafficLevelEnum = TrafficLevelEnum.MEDIUM
    weather: WeatherEnum = WeatherEnum.CLEAR
    warehouse_load_multiplier: float = Field(1.0, ge=0.5, le=2.0)
    supplier_delay_multiplier: float = Field(1.0, ge=0.5, le=2.0)
    vehicle_availability: float = Field(1.0, ge=0.5, le=1.0)

class SimulationResult(BaseModel):
    revenue: float
    profit: float
    inventory_turnover: float
    delay_percentage: float
    recommendations: List[str]

# ==============================
# Dashboard KPIs schemas
# ==============================

class KPIResponse(BaseModel):
    total_revenue: float
    total_orders: int
    total_profit: float
    delayed_shipments: int
    average_delay_hours: float
    forecast_accuracy: float
    inventory_status: Dict[str, int]  # e.g., {"In Stock": 150, "Low Stock": 20}
    shipment_trends: List[Dict[str, Any]]  # {date, shipments, delayed}

# ==============================
# User Authentication schemas (optional)
# ==============================

class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

# ==============================
# General response wrapper
# ==============================

def success_response(data: Any = None, message: str = "Success") -> dict:
    return {"success": True, "message": message, "data": data}

def error_response(message: str = "Error", data: Any = None) -> dict:
    return {"success": False, "message": message, "data": data}