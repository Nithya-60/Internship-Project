# crud.py
# Database CRUD operations for the Supply Chain Digital Twin application.

from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc, asc, case
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any, Tuple
import pandas as pd
import logging
from models import (
    Shipment, Order, OrderItem, Customer, Product, Inventory, 
    Warehouse, Supplier, Forecast, Vehicle, Employee
)
from schemas import (
    ShipmentCreate, ShipmentUpdate, SupplierCreate,
    PredictionRequest, SimulationParameters
)
from config import logger

# ==============================
# Shipment CRUD
# ==============================

def create_shipment(db: Session, shipment_data: ShipmentCreate) -> Shipment:
    """Create a new shipment record."""
    shipment = Shipment(**shipment_data.dict())
    db.add(shipment)
    db.commit()
    db.refresh(shipment)
    return shipment

def get_shipment(db: Session, shipment_id: str) -> Optional[Shipment]:
    """Get a shipment by its unique shipment_id."""
    return db.query(Shipment).filter(Shipment.shipment_id == shipment_id).first()

def get_shipments(
    db: Session, 
    skip: int = 0, 
    limit: int = 100,
    delay_status: Optional[str] = None,
    carrier: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> List[Shipment]:
    """Get a list of shipments with optional filters."""
    query = db.query(Shipment)
    if delay_status:
        query = query.filter(Shipment.delay_status == delay_status)
    if carrier:
        query = query.filter(Shipment.carrier == carrier)
    if start_date:
        query = query.filter(Shipment.order_date >= start_date)
    if end_date:
        query = query.filter(Shipment.order_date <= end_date)
    return query.order_by(desc(Shipment.order_date)).offset(skip).limit(limit).all()

def update_shipment(db: Session, shipment_id: str, update_data: ShipmentUpdate) -> Optional[Shipment]:
    """Update a shipment record."""
    shipment = get_shipment(db, shipment_id)
    if not shipment:
        return None
    for key, value in update_data.dict(exclude_unset=True).items():
        setattr(shipment, key, value)
    db.commit()
    db.refresh(shipment)
    return shipment

def delete_shipment(db: Session, shipment_id: str) -> bool:
    """Delete a shipment record."""
    shipment = get_shipment(db, shipment_id)
    if not shipment:
        return False
    db.delete(shipment)
    db.commit()
    return True

def bulk_insert_shipments_from_df(db: Session, df: pd.DataFrame) -> int:
    """
    Bulk insert shipments from a pandas DataFrame (matching CSV structure).
    Skips duplicates based on shipment_id.
    Returns number of inserted rows.
    """
    inserted = 0
    for _, row in df.iterrows():
        # Check if shipment already exists
        existing = db.query(Shipment).filter(Shipment.shipment_id == row['Shipment_ID']).first()
        if existing:
            continue
        # Map columns to model fields
        shipment_data = {
            'shipment_id': row['Shipment_ID'],
            'order_date': pd.to_datetime(row['Order_Date']).date(),
            'dispatch_date': pd.to_datetime(row['Dispatch_Date']).date(),
            'delivery_date': pd.to_datetime(row['Delivery_Date']).date(),
            'origin_city': row['Origin_City'],
            'destination_city': row['Destination_City'],
            'distance_km': float(row['Distance_km']),
            'vehicle_type': row['Vehicle_Type'],
            'carrier': row['Carrier'],
            'weather': row['Weather'] if pd.notna(row['Weather']) else None,
            'traffic_level': row['Traffic_Level'] if pd.notna(row['Traffic_Level']) else None,
            'fuel_price': float(row['Fuel_Price']) if pd.notna(row['Fuel_Price']) else None,
            'driver_experience': float(row['Driver_Experience']) if pd.notna(row['Driver_Experience']) else None,
            'vehicle_age': int(row['Vehicle_Age']) if pd.notna(row['Vehicle_Age']) else None,
            'package_weight': float(row['Package_Weight']) if pd.notna(row['Package_Weight']) else None,
            'warehouse_load': row['Warehouse_Load'] if pd.notna(row['Warehouse_Load']) else None,
            'delivery_priority': row['Delivery_Priority'] if pd.notna(row['Delivery_Priority']) else None,
            'expected_delivery_hours': float(row['Expected_Delivery_Hours']) if pd.notna(row['Expected_Delivery_Hours']) else None,
            'delivery_time_hours': float(row['Delivery_Time_Hours']) if pd.notna(row['Delivery_Time_Hours']) else None,
            'delay_hours': float(row['Delay_Hours']) if pd.notna(row['Delay_Hours']) else 0.0,
            'delay_status': row['Delay_Status'] if pd.notna(row['Delay_Status']) else 'No'
        }
        # Remove None values for fields that can be null
        shipment = Shipment(**shipment_data)
        db.add(shipment)
        inserted += 1
        if inserted % 100 == 0:
            db.commit()
    db.commit()
    return inserted

# ==============================
# Order CRUD
# ==============================

def create_order(db: Session, customer_id: int, order_date: date, items: List[Dict]) -> Order:
    """Create an order with items. items: list of {product_id, quantity}."""
    total = 0.0
    order = Order(
        order_number=f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        customer_id=customer_id,
        order_date=order_date,
        status="Pending"
    )
    db.add(order)
    db.flush()
    for item_data in items:
        product = db.query(Product).filter(Product.id == item_data['product_id']).first()
        if product:
            unit_price = float(product.unit_price)
            item = OrderItem(
                order_id=order.id,
                product_id=item_data['product_id'],
                quantity=item_data['quantity'],
                unit_price=unit_price,
                total_price=unit_price * item_data['quantity']
            )
            total += item.total_price
            db.add(item)
    order.total_amount = total
    db.commit()
    db.refresh(order)
    return order

def get_orders(db: Session, skip: int = 0, limit: int = 100) -> List[Order]:
    return db.query(Order).order_by(desc(Order.order_date)).offset(skip).limit(limit).all()

# ==============================
# Product CRUD
# ==============================

def create_product(db: Session, sku: str, name: str, unit_price: float, supplier_id: int, **kwargs) -> Product:
    product = Product(
        sku=sku,
        product_name=name,
        unit_price=unit_price,
        supplier_id=supplier_id,
        **kwargs
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

def get_products(db: Session, skip: int = 0, limit: int = 100) -> List[Product]:
    return db.query(Product).offset(skip).limit(limit).all()

def get_product(db: Session, product_id: int) -> Optional[Product]:
    return db.query(Product).filter(Product.id == product_id).first()

# ==============================
# Inventory CRUD
# ==============================

def get_inventory(db: Session, warehouse_id: Optional[int] = None) -> List[Inventory]:
    query = db.query(Inventory)
    if warehouse_id:
        query = query.filter(Inventory.warehouse_id == warehouse_id)
    return query.all()

def update_inventory(db: Session, product_id: int, warehouse_id: int, quantity: int) -> Optional[Inventory]:
    inventory = db.query(Inventory).filter(
        Inventory.product_id == product_id,
        Inventory.warehouse_id == warehouse_id
    ).first()
    if inventory:
        inventory.quantity = quantity
        inventory.last_updated = datetime.utcnow()
        product = db.query(Product).filter(Product.id == product_id).first()
        if product:
            inventory.stock_value = quantity * float(product.unit_price)
        db.commit()
        db.refresh(inventory)
    else:
        product = db.query(Product).filter(Product.id == product_id).first()
        unit_price = float(product.unit_price) if product else 0.0
        inventory = Inventory(
            product_id=product_id,
            warehouse_id=warehouse_id,
            quantity=quantity,
            stock_value=quantity * unit_price
        )
        db.add(inventory)
        db.commit()
        db.refresh(inventory)
    return inventory

def get_low_stock_alerts(db: Session, threshold: int = 5) -> List[Dict]:
    """Return inventory items where quantity <= reorder_point."""
    items = db.query(Inventory, Product).join(Product).filter(
        Inventory.quantity <= Inventory.reorder_point
    ).all()
    alerts = []
    for inv, prod in items:
        alerts.append({
            'product_id': prod.id,
            'product_name': prod.product_name,
            'sku': prod.sku,
            'current_stock': inv.quantity,
            'reorder_point': inv.reorder_point,
            'warehouse_id': inv.warehouse_id,
            'urgency': 'Critical' if inv.quantity <= inv.safety_stock else 'High'
        })
    return alerts

# ==============================
# Supplier CRUD
# ==============================

def create_supplier(db: Session, supplier_data: SupplierCreate) -> Supplier:
    supplier = Supplier(**supplier_data.dict())
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier

def get_suppliers(db: Session, skip: int = 0, limit: int = 100) -> List[Supplier]:
    return db.query(Supplier).offset(skip).limit(limit).all()

def get_supplier(db: Session, supplier_id: int) -> Optional[Supplier]:
    return db.query(Supplier).filter(Supplier.id == supplier_id).first()

def update_supplier_performance(db: Session, supplier_id: int, **metrics) -> Optional[Supplier]:
    supplier = get_supplier(db, supplier_id)
    if not supplier:
        return None
    for key, value in metrics.items():
        if hasattr(supplier, key):
            setattr(supplier, key, value)
    db.commit()
    db.refresh(supplier)
    return supplier

# ==============================
# Warehouse CRUD
# ==============================

def get_warehouses(db: Session) -> List[Warehouse]:
    return db.query(Warehouse).all()

def get_warehouse(db: Session, warehouse_id: int) -> Optional[Warehouse]:
    return db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()

# ==============================
# Dashboard Analytics (SQLite Compatible)
# ==============================

def get_kpis(db: Session) -> Dict[str, Any]:
    """Calculate dashboard KPIs."""
    try:
        total_orders = db.query(func.count(Order.id)).scalar() or 0
        
        total_revenue = db.query(func.sum(Order.total_amount)).scalar()
        total_revenue = float(total_revenue) if total_revenue else 0.0
        
        total_profit = total_revenue * 0.20
        
        delayed_shipments = db.query(
            func.sum(case((Shipment.delay_status == 'Yes', 1), else_=0))
        ).scalar() or 0
        
        avg_delay = db.query(func.avg(Shipment.delay_hours)).filter(Shipment.delay_status == 'Yes').scalar() or 0.0
        avg_delay = float(avg_delay)
        
        inventory_items = db.query(Inventory).all()
        in_stock = sum(1 for i in inventory_items if i.quantity > i.reorder_point)
        low_stock = sum(1 for i in inventory_items if i.quantity <= i.reorder_point and i.quantity > i.safety_stock)
        critical = sum(1 for i in inventory_items if i.quantity <= i.safety_stock)
        inventory_status = {"In Stock": in_stock, "Low Stock": low_stock, "Critical": critical}
        
        # Shipment trends
        thirty_days_ago = date.today() - timedelta(days=30)
        trends = db.query(
            Shipment.order_date,
            func.count(Shipment.id).label('total'),
            func.sum(case((Shipment.delay_status == 'Yes', 1), else_=0)).label('delayed')
        ).filter(Shipment.order_date >= thirty_days_ago).group_by(Shipment.order_date).order_by(Shipment.order_date).all()
        
        shipment_trends = [
            {'date': t.order_date.strftime('%Y-%m-%d'), 'shipments': t.total, 'delayed': t.delayed}
            for t in trends
        ]
        
        return {
            'total_revenue': total_revenue,
            'total_orders': total_orders,
            'total_profit': total_profit,
            'delayed_shipments': delayed_shipments,
            'average_delay_hours': avg_delay,
            'forecast_accuracy': 0.85,
            'inventory_status': inventory_status,
            'shipment_trends': shipment_trends
        }
    except Exception as e:
        logger.error(f"Error in get_kpis: {e}")
        return {
            'total_revenue': 0.0,
            'total_orders': 0,
            'total_profit': 0.0,
            'delayed_shipments': 0,
            'average_delay_hours': 0.0,
            'forecast_accuracy': 0.0,
            'inventory_status': {"In Stock": 0, "Low Stock": 0, "Critical": 0},
            'shipment_trends': []
        }

def get_shipment_trends(db: Session, days: int = 30) -> List[Dict]:
    """Get daily shipment counts and delay rates for the last N days."""
    latest_date = db.query(func.max(Shipment.order_date)).scalar()
    anchor_date = latest_date or date.today()
    start_date = anchor_date - timedelta(days=days)
    results = db.query(
        Shipment.order_date,
        func.count(Shipment.id).label('total'),
        func.sum(case((Shipment.delay_status == 'Yes', 1), else_=0)).label('delayed')
    ).filter(Shipment.order_date >= start_date).group_by(Shipment.order_date).order_by(Shipment.order_date).all()
    return [
        {'date': r.order_date.strftime('%Y-%m-%d'), 'shipments': r.total, 'delayed': r.delayed}
        for r in results
    ]

def get_carrier_performance(db: Session) -> List[Dict]:
    """Get performance metrics per carrier."""
    results = db.query(
        Shipment.carrier,
        func.count(Shipment.id).label('total_shipments'),
        func.sum(case((Shipment.delay_status == 'Yes', 1), else_=0)).label('delayed'),
        func.avg(Shipment.delay_hours).label('avg_delay_hours')
    ).group_by(Shipment.carrier).all()
    return [
        {
            'carrier': r.carrier,
            'total_shipments': r.total_shipments,
            'delayed': r.delayed,
            'on_time_rate': 1 - (r.delayed / r.total_shipments) if r.total_shipments > 0 else 1.0,
            'avg_delay_hours': float(r.avg_delay_hours) if r.avg_delay_hours else 0.0
        }
        for r in results
    ]

# ==============================
# Digital Twin Simulation (data retrieval)
# ==============================

def get_simulation_base_data(db: Session) -> Dict[str, Any]:
    """Get baseline data for digital twin simulation."""
    try:
        total_shipments = db.query(func.count(Shipment.id)).scalar() or 0
        
        total_revenue = db.query(func.sum(Order.total_amount)).scalar()
        total_revenue = float(total_revenue) if total_revenue else 0.0
        total_profit = total_revenue * 0.20
        
        total_inventory_value = db.query(func.sum(Inventory.stock_value)).scalar()
        total_inventory_value = float(total_inventory_value) if total_inventory_value else 1.0
        inventory_turnover = total_revenue / total_inventory_value if total_inventory_value > 0 else 0.0
        
        delayed = db.query(func.count(Shipment.id)).filter(Shipment.delay_status == 'Yes').scalar() or 0
        delay_percentage = (delayed / total_shipments * 100) if total_shipments > 0 else 0.0
        
        return {
            'total_shipments': total_shipments,
            'total_revenue': total_revenue,
            'total_profit': total_profit,
            'inventory_turnover': inventory_turnover,
            'delay_percentage': delay_percentage
        }
    except Exception as e:
        logger.error(f"Error in get_simulation_base_data: {e}")
        return {
            'total_shipments': 0,
            'total_revenue': 0.0,
            'total_profit': 0.0,
            'inventory_turnover': 0.0,
            'delay_percentage': 0.0
        }