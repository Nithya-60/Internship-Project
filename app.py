# app.py
# Main FastAPI application entry point for the Supply Chain Digital Twin.

import os
import logging
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, status, Request, Form, File, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
import pandas as pd
import json
from datetime import date, datetime, timedelta
import random

from config import APP_TITLE, APP_VERSION, DEBUG, DATASET_DIR, MODELS_DIR, logger
from database import get_db, init_db
from models import Customer, Supplier, Product, Warehouse, Inventory, Order, OrderItem, Shipment
from crud import (
    get_shipments, get_shipment, create_shipment, update_shipment, delete_shipment,
    bulk_insert_shipments_from_df, get_kpis, get_shipment_trends, get_carrier_performance,
    get_inventory, get_low_stock_alerts, get_products, get_product,
    get_suppliers, get_supplier, get_warehouses, get_warehouse,
    create_order, get_orders, update_inventory, get_simulation_base_data
)
from schemas import (
    ShipmentCreate, ShipmentUpdate, PredictionRequest,
    PredictionResponse, ForecastRequest, ForecastResponse,
    InventoryStatusResponse, ReorderRecommendation,
    SupplierRiskScore, SimulationParameters, SimulationResult,
    success_response, error_response
)
from prediction import (
    predict_delay, forecast_demand, optimize_inventory,
    score_suppliers, run_simulation
)

# ==============================
# FastAPI App Initialization
# ==============================

app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    debug=DEBUG,
    description="AI-Powered Supply Chain Digital Twin with Predictive Analytics"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Templates - standard setup
templates_dir = Path(__file__).parent / "templates"
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))


def render_template(request: Request, name: str, context: dict):
    """Render a Jinja template using the current Starlette-compatible signature."""
    return templates.TemplateResponse(
        request=request,
        name=name,
        context=context,
    )

# ==============================
# Database Initialization & Data Loading
# ==============================

def seed_initial_data(db: Session):
    """Seed suppliers, products, warehouses, inventory, orders if empty."""
    # Check if suppliers exist
    if db.query(Customer).count() > 0 or db.query(Supplier).count() > 0:
        return

    logger.info("Seeding initial data...")

    # Customers
    customers = [
        Customer(customer_name="ABC Retail", email="abc@retail.com", city="Mumbai"),
        Customer(customer_name="XYZ Corp", email="xyz@corp.com", city="Delhi"),
        Customer(customer_name="Global Traders", email="global@traders.com", city="Bengaluru"),
    ]
    for c in customers:
        db.add(c)
    db.commit()

    # Suppliers
    suppliers = [
        Supplier(supplier_name="Express Logistics", lead_time_days=3, reliability_score=0.95),
        Supplier(supplier_name="Swift Transport", lead_time_days=5, reliability_score=0.88),
        Supplier(supplier_name="Reliable Carriers", lead_time_days=4, reliability_score=0.92),
    ]
    for s in suppliers:
        db.add(s)
    db.commit()

    # Products
    products = [
        Product(sku="PROD001", product_name="Product A", unit_price=25.00, supplier_id=1),
        Product(sku="PROD002", product_name="Product B", unit_price=35.00, supplier_id=2),
        Product(sku="PROD003", product_name="Product C", unit_price=45.00, supplier_id=3),
    ]
    for p in products:
        db.add(p)
    db.commit()

    # Warehouses
    warehouses = [
        Warehouse(warehouse_name="Main Warehouse", location_city="Mumbai"),
        Warehouse(warehouse_name="Secondary Warehouse", location_city="Delhi"),
    ]
    for w in warehouses:
        db.add(w)
    db.commit()

    # Inventory
    inventory = [
        Inventory(product_id=1, warehouse_id=1, quantity=100, safety_stock=20, reorder_point=50, stock_value=2500),
        Inventory(product_id=2, warehouse_id=1, quantity=75, safety_stock=15, reorder_point=40, stock_value=2625),
        Inventory(product_id=3, warehouse_id=2, quantity=50, safety_stock=10, reorder_point=30, stock_value=2250),
    ]
    for i in inventory:
        db.add(i)
    db.commit()

    # Orders with items (last 10 days)
    for i in range(1, 11):
        order = Order(
            order_number=f"ORD-{i:04d}",
            customer_id=random.choice([1, 2, 3]),
            order_date=date.today() - timedelta(days=i),
            total_amount=0.0,
            status="Delivered"
        )
        db.add(order)
        db.flush()
        for _ in range(random.randint(1, 3)):
            p = random.choice([1, 2, 3])
            qty = random.randint(1, 10)
            price = 25.0 if p == 1 else 35.0 if p == 2 else 45.0
            item = OrderItem(
                order_id=order.id,
                product_id=p,
                quantity=qty,
                unit_price=price,
                total_price=qty * price
            )
            db.add(item)
            order.total_amount += item.total_price
    db.commit()

    logger.info("Initial data seeded successfully.")

def load_initial_data(db: Session):
    """Load shipments from CSV if the table is empty."""
    from models import Shipment
    if db.query(Shipment).count() > 0:
        return
    csv_path = DATASET_DIR / "shipment_delay_cleaned.csv"
    if csv_path.exists():
        df = pd.read_csv(csv_path)
        inserted = bulk_insert_shipments_from_df(db, df)
        logger.info(f"Loaded {inserted} shipments from CSV.")
    else:
        logger.warning("CSV file not found, skipping initial data load.")

@app.on_event("startup")
async def startup_event():
    logger.info("Starting Supply Chain Digital Twin application...")
    init_db()
    # Load data
    db = next(get_db())
    try:
        load_initial_data(db)
        seed_initial_data(db)
    except Exception as e:
        logger.error(f"Error loading data: {e}")
    finally:
        db.close()

# ==============================
# Web Pages (HTML Responses)
# ==============================

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return render_template(request, "login.html", {"request": request, "now": datetime.now()})

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return render_template(request, "login.html", {"request": request, "now": datetime.now()})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request, db: Session = Depends(get_db)):
    kpis = get_kpis(db)
    trends = get_shipment_trends(db)
    carriers = get_carrier_performance(db)
    return render_template(request, "dashboard.html", {
        "request": request,
        "kpis": kpis,
        "trends": trends,
        "carriers": carriers,
        "now": datetime.now()
    })

@app.get("/predict", response_class=HTMLResponse)
async def predict_page(request: Request):
    return render_template(request, "predict.html", {"request": request, "now": datetime.now()})

@app.get("/forecast", response_class=HTMLResponse)
async def forecast_page(request: Request, db: Session = Depends(get_db)):
    products = get_products(db)
    warehouses = get_warehouses(db)
    return render_template(request, "forecast.html", {
        "request": request,
        "products": products,
        "warehouses": warehouses,
        "now": datetime.now()
    })

@app.get("/inventory", response_class=HTMLResponse)
async def inventory_page(request: Request, db: Session = Depends(get_db)):
    inventory = get_inventory(db)
    alerts = get_low_stock_alerts(db)
    return render_template(request, "inventory.html", {
        "request": request,
        "inventory": inventory,
        "alerts": alerts,
        "now": datetime.now()
    })

@app.get("/suppliers", response_class=HTMLResponse)
async def suppliers_page(request: Request, db: Session = Depends(get_db)):
    suppliers = get_suppliers(db)
    risk_scores = score_suppliers(db)
    return render_template(request, "suppliers.html", {
        "request": request,
        "suppliers": suppliers,
        "risk_scores": risk_scores,
        "now": datetime.now()
    })

@app.get("/digital_twin", response_class=HTMLResponse)
async def digital_twin_page(request: Request):
    return render_template(request, "digital_twin.html", {"request": request, "now": datetime.now()})

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return render_template(request, "register.html", {"request": request, "now": datetime.now()})

# ==============================
# API Endpoints (unchanged)
# ==============================

@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/api")
async def api_root():
    return {"application": APP_TITLE, "version": APP_VERSION, "status": "running"}

@app.get("/api/shipments", response_model=List[ShipmentCreate])
async def get_all_shipments(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return get_shipments(db, skip=skip, limit=limit)

@app.get("/api/shipments/{shipment_id}", response_model=ShipmentCreate)
async def get_shipment_by_id(shipment_id: str, db: Session = Depends(get_db)):
    shipment = get_shipment(db, shipment_id)
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment

@app.post("/api/shipments", response_model=ShipmentCreate)
async def create_new_shipment(shipment: ShipmentCreate, db: Session = Depends(get_db)):
    return create_shipment(db, shipment)

@app.put("/api/shipments/{shipment_id}", response_model=ShipmentCreate)
async def update_existing_shipment(shipment_id: str, update_data: ShipmentUpdate, db: Session = Depends(get_db)):
    shipment = update_shipment(db, shipment_id, update_data)
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment

@app.delete("/api/shipments/{shipment_id}")
async def delete_existing_shipment(shipment_id: str, db: Session = Depends(get_db)):
    success = delete_shipment(db, shipment_id)
    if not success:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return success_response(message="Shipment deleted successfully")

@app.post("/api/predict", response_model=PredictionResponse)
async def predict_delay_api(request: PredictionRequest):
    return predict_delay(request)

@app.post("/api/forecast", response_model=ForecastResponse)
async def forecast_demand_api(request: ForecastRequest, db: Session = Depends(get_db)):
    return forecast_demand(db, request)

@app.get("/api/inventory", response_model=InventoryStatusResponse)
async def get_inventory_status(warehouse_id: Optional[int] = None, db: Session = Depends(get_db)):
    inventory = get_inventory(db, warehouse_id)
    items = []
    for inv in inventory:
        product = inv.product
        warehouse = inv.warehouse
        items.append({
            "product_id": product.id,
            "product_name": product.product_name,
            "sku": product.sku,
            "warehouse_id": warehouse.id,
            "warehouse_name": warehouse.warehouse_name,
            "quantity": inv.quantity,
            "safety_stock": inv.safety_stock,
            "reorder_point": inv.reorder_point,
            "reorder_quantity": inv.reorder_quantity,
            "stock_value": float(inv.stock_value) if inv.stock_value else 0.0
        })
    total_value = sum(item["stock_value"] for item in items)
    alerts = get_low_stock_alerts(db)
    return InventoryStatusResponse(
        items=items,
        total_items=len(items),
        total_value=total_value,
        low_stock_alerts=alerts
    )

@app.get("/api/inventory/reorder", response_model=List[ReorderRecommendation])
async def get_reorder_recommendations(db: Session = Depends(get_db)):
    return optimize_inventory(db)

@app.put("/api/inventory/{product_id}")
async def update_inventory_quantity(product_id: int, warehouse_id: int, quantity: int, db: Session = Depends(get_db)):
    inv = update_inventory(db, product_id, warehouse_id, quantity)
    if not inv:
        raise HTTPException(status_code=404, detail="Product or warehouse not found")
    return success_response(data={"quantity": quantity}, message="Inventory updated")

@app.get("/api/suppliers", response_model=List[SupplierRiskScore])
async def get_supplier_risk_scores(db: Session = Depends(get_db)):
    return score_suppliers(db)

@app.post("/api/digital_twin", response_model=SimulationResult)
async def simulate_digital_twin(params: SimulationParameters, db: Session = Depends(get_db)):
    return run_simulation(db, params)

@app.get("/api/dashboard/kpis")
async def get_dashboard_kpis(db: Session = Depends(get_db)):
    return get_kpis(db)

@app.get("/api/dashboard/trends")
async def get_dashboard_trends(days: int = 30, db: Session = Depends(get_db)):
    return get_shipment_trends(db, days)

@app.get("/api/dashboard/carriers")
async def get_dashboard_carriers(db: Session = Depends(get_db)):
    return get_carrier_performance(db)

@app.post("/api/train")
async def train_models():
    try:
        import train_model as tm
        tm.main()
        return success_response(message="Models retrained successfully")
    except Exception as e:
        logger.error(f"Training failed: {e}")
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")

@app.post("/api/import_csv")
async def import_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        df = pd.read_csv(file.file)
        inserted = bulk_insert_shipments_from_df(db, df)
        return success_response(data={"inserted": inserted}, message=f"Imported {inserted} shipments")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading CSV: {str(e)}")

# ==============================
# Error Handlers
# ==============================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(message=exc.detail)
    )

# ==============================
# Run with Uvicorn
# ==============================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=DEBUG
    )
