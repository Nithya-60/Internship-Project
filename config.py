# config.py
import os
import logging
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = BASE_DIR / "Dataset"
if not DATASET_DIR.exists():
    DATASET_DIR = BASE_DIR / "dataset"
MODELS_DIR = BASE_DIR / "saved_models"

DATASET_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

# Database URL – read from environment variable (Render sets this)
# Fallback to SQLite for local development
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./supply_chain.db"
)

DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "supply_chain_db")

DELAY_MODEL_FILE = MODELS_DIR / "delay_model.pkl"
DEMAND_MODEL_FILE = MODELS_DIR / "demand_model.pkl"
SUPPLIER_RISK_MODEL_FILE = MODELS_DIR / "supplier_risk_model.pkl"

FEATURES_FOR_DELAY = [
    "Distance_km", "Weather", "Traffic_Level", "Fuel_Price",
    "Driver_Experience", "Vehicle_Age", "Package_Weight",
    "Warehouse_Load", "Delivery_Priority"
]

TARGET = "Delay_Status"

CATEGORICAL_FEATURES = ["Weather", "Traffic_Level", "Delivery_Priority"]

LOGGING_LEVEL = os.getenv("LOGGING_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOGGING_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()]
)

logger = logging.getLogger("supply_chain_app")

APP_TITLE = "AI-Powered Supply Chain Digital Twin"
APP_VERSION = "1.0.0"
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

POWER_BI_EXPORT_PATH = Path(os.getenv(
    "EXPORT_DIR", "/tmp/exports" if os.getenv("VERCEL") else str(BASE_DIR / "exports")
))
POWER_BI_EXPORT_PATH.mkdir(parents=True, exist_ok=True)