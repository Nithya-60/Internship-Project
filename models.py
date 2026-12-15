# models.py
# SQLAlchemy ORM models for the Supply Chain Digital Twin database.

from sqlalchemy import (
    Column, Integer, String, Float, Date, DateTime, Boolean, 
    ForeignKey, Text, Enum, Index, DECIMAL
)
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base
import enum

# Enums for categorical fields
class WeatherEnum(str, enum.Enum):
    CLEAR = "Clear"
    RAINY = "Rainy"
    STORM = "Storm"
    FOGGY = "Foggy"
    SNOWY = "Snowy"

class TrafficLevelEnum(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

class DeliveryPriorityEnum(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

class DelayStatusEnum(str, enum.Enum):
    YES = "Yes"
    NO = "No"

class VehicleTypeEnum(str, enum.Enum):
    TRUCK = "Truck"
    VAN = "Van"
    BIKE = "Bike"

class OrderStatusEnum(str, enum.Enum):
    PENDING = "Pending"
    PROCESSING = "Processing"
    SHIPPED = "Shipped"
    DELIVERED = "Delivered"
    CANCELLED = "Cancelled"

class RiskLevelEnum(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

# ==============================
# Core Business Tables
# ==============================

class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True)
    phone = Column(String(20))
    address = Column(Text)
    city = Column(String(50))
    state = Column(String(50))
    country = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

    orders = relationship("Order", back_populates="customer")

class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    supplier_name = Column(String(100), nullable=False)
    contact_person = Column(String(100))
    email = Column(String(100), unique=True)
    phone = Column(String(20))
    address = Column(Text)
    city = Column(String(50))
    country = Column(String(50))
    lead_time_days = Column(Integer, default=5)
    reliability_score = Column(Float, default=0.85)
    risk_level = Column(Enum(RiskLevelEnum, values_callable=lambda enum_cls: [item.value for item in enum_cls]), default=RiskLevelEnum.MEDIUM)
    average_delay_hours = Column(Float, default=0.0)
    total_shipments = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    products = relationship("Product", back_populates="supplier")
    performances = relationship("SupplierPerformance", back_populates="supplier")

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, index=True, nullable=False)
    product_name = Column(String(200), nullable=False)
    description = Column(Text)
    category = Column(String(50))
    unit_price = Column(DECIMAL(10, 2), nullable=False)
    weight_kg = Column(Float)
    dimensions = Column(String(50))
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    supplier = relationship("Supplier", back_populates="products")
    inventory_items = relationship("Inventory", back_populates="product")
    order_items = relationship("OrderItem", back_populates="product")
    forecast_items = relationship("Forecast", back_populates="product")

class Warehouse(Base):
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True, index=True)
    warehouse_name = Column(String(100), nullable=False)
    location_city = Column(String(50))
    location_state = Column(String(50))
    capacity_sqft = Column(Float)
    current_load = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    inventory_items = relationship("Inventory", back_populates="warehouse")
    shipments_origin = relationship("Shipment", foreign_keys="Shipment.origin_warehouse_id", back_populates="origin_warehouse")
    shipments_destination = relationship("Shipment", foreign_keys="Shipment.destination_warehouse_id", back_populates="destination_warehouse")

class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_number = Column(String(50), unique=True, nullable=False)
    vehicle_type = Column(Enum(VehicleTypeEnum, values_callable=lambda enum_cls: [item.value for item in enum_cls]), nullable=False)
    capacity_kg = Column(Float)
    fuel_efficiency_kmpl = Column(Float)
    age_years = Column(Integer, default=0)
    driver_name = Column(String(100))
    driver_experience_years = Column(Float, default=0.0)
    is_available = Column(Boolean, default=True)
    last_maintenance_date = Column(Date)
    created_at = Column(DateTime, default=datetime.utcnow)

    shipments = relationship("Shipment", back_populates="vehicle")

class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    employee_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True)
    phone = Column(String(20))
    role = Column(String(50))
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), index=True)
    hire_date = Column(Date)
    salary = Column(DECIMAL(10, 2))
    created_at = Column(DateTime, default=datetime.utcnow)

    warehouse = relationship("Warehouse")

# ==============================
# Order Management Tables
# ==============================

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(50), unique=True, index=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), index=True)
    order_date = Column(Date, nullable=False)
    total_amount = Column(DECIMAL(12, 2))
    status = Column(Enum(OrderStatusEnum, values_callable=lambda enum_cls: [item.value for item in enum_cls]), default=OrderStatusEnum.PENDING)
    shipping_address = Column(Text)
    billing_address = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")
    shipments = relationship("Shipment", back_populates="order")

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), index=True)
    product_id = Column(Integer, ForeignKey("products.id"), index=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(DECIMAL(10, 2), nullable=False)
    total_price = Column(DECIMAL(12, 2))

    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")

# ==============================
# Inventory Table
# ==============================

class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), index=True)
    quantity = Column(Integer, default=0)
    safety_stock = Column(Integer, default=10)
    reorder_point = Column(Integer, default=20)
    reorder_quantity = Column(Integer, default=50)
    stock_value = Column(DECIMAL(12, 2))
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    product = relationship("Product", back_populates="inventory_items")
    warehouse = relationship("Warehouse", back_populates="inventory_items")

    __table_args__ = (
        Index("idx_inventory_product_warehouse", "product_id", "warehouse_id"),
    )

# ==============================
# Shipments Table (matches CSV)
# ==============================

class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(String(50), unique=True, index=True, nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), index=True, nullable=True)
    order_date = Column(Date)
    dispatch_date = Column(Date)
    delivery_date = Column(Date)
    origin_city = Column(String(50))
    destination_city = Column(String(50))
    distance_km = Column(Float)
    vehicle_type = Column(Enum(VehicleTypeEnum, values_callable=lambda enum_cls: [item.value for item in enum_cls]))
    carrier = Column(String(50))
    weather = Column(Enum(WeatherEnum, values_callable=lambda enum_cls: [item.value for item in enum_cls]))
    traffic_level = Column(Enum(TrafficLevelEnum, values_callable=lambda enum_cls: [item.value for item in enum_cls]))
    fuel_price = Column(Float)
    driver_experience = Column(Float)
    vehicle_age = Column(Integer)
    package_weight = Column(Float)
    warehouse_load = Column(Enum(TrafficLevelEnum, values_callable=lambda enum_cls: [item.value for item in enum_cls]))
    delivery_priority = Column(Enum(DeliveryPriorityEnum, values_callable=lambda enum_cls: [item.value for item in enum_cls]))
    expected_delivery_hours = Column(Float)
    delivery_time_hours = Column(Float)
    delay_hours = Column(Float, default=0.0)
    delay_status = Column(Enum(DelayStatusEnum, values_callable=lambda enum_cls: [item.value for item in enum_cls]), default=DelayStatusEnum.NO)
    origin_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), index=True, nullable=True)
    destination_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), index=True, nullable=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), index=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order", back_populates="shipments")
    origin_warehouse = relationship("Warehouse", foreign_keys=[origin_warehouse_id])
    destination_warehouse = relationship("Warehouse", foreign_keys=[destination_warehouse_id])
    vehicle = relationship("Vehicle", back_populates="shipments")

    __table_args__ = (
        Index("idx_shipment_order_date", "order_date"),
        Index("idx_shipment_carrier", "carrier"),
        Index("idx_shipment_delay_status", "delay_status"),
    )

# ==============================
# Forecast Table
# ==============================

class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), index=True)
    forecast_date = Column(Date, nullable=False)
    forecast_quantity = Column(Integer, nullable=False)
    confidence_lower = Column(Integer)
    confidence_upper = Column(Integer)
    actual_quantity = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="forecast_items")

    __table_args__ = (
        Index("idx_forecast_product_date", "product_id", "forecast_date"),
    )

# ==============================
# Supplier Performance (for risk scoring)
# ==============================

class SupplierPerformance(Base):
    __tablename__ = "supplier_performance"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), index=True)
    evaluation_date = Column(Date, nullable=False)
    on_time_delivery_rate = Column(Float)
    average_lead_time = Column(Float)
    quality_score = Column(Float)
    communication_score = Column(Float)
    risk_score = Column(Float)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    supplier = relationship("Supplier", back_populates="performances")