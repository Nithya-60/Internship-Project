# AI-Powered Supply Chain Digital Twin

FastAPI web application for shipment-delay prediction, demand forecasting, inventory monitoring, supplier risk scoring, and digital-twin scenario simulation.

## Requirements

- Python 3.11
- Git
- SQLite for local development, or PostgreSQL for a persistent hosted database

## Run locally

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python train_model.py
uvicorn app:app --reload
```

Open http://127.0.0.1:8000. API documentation is available at `/docs`; the health endpoint is `/health`.

The application creates its tables on startup, imports `Dataset/shipment_delay_cleaned.csv` once, and seeds the sample customer, supplier, product, warehouse, inventory, and order records. Local development uses `sqlite:///./supply_chain.db` automatically.

## Deploy to Render (recommended)

1. Push the contents of this project folder to a GitHub repository.
2. In Render, choose **New + → Blueprint** and connect the repository.
3. Select the repository root (the folder containing `render.yaml`).
4. Render reads `render.yaml`, installs dependencies, trains the delay model, provisions PostgreSQL, and starts Uvicorn.
5. Wait for the service health check at `/health` to pass, then open the generated `onrender.com` URL.

The Blueprint configures `DATABASE_URL` from the provisioned Render PostgreSQL database. Keep that database attached to the service to retain application data across deploys. Do not commit database passwords or other secrets.

## Deploy to Vercel (alternative)

This repository also includes `vercel.json` and `api/index.py` for Vercel's Python function runtime.

1. Import the GitHub repository into Vercel.
2. Set the project root to this folder and deploy.
3. Add a `DATABASE_URL` environment variable pointing to a reachable PostgreSQL database (use a pooled/SSL connection string supplied by your database provider).
4. Redeploy after adding the environment variable.

Vercel's function filesystem is not a persistent database. Do not rely on the default SQLite database for a hosted Vercel deployment. The trained delay model is included under `saved_models/`.

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./supply_chain.db` |
| `DEBUG` | FastAPI debug mode | `false` |
| `LOGGING_LEVEL` | Logging level | `INFO` |

For PostgreSQL, use a `postgresql://...` or `postgres://...` URL; the application normalizes it to the psycopg 3 driver format. SQLite is configured for threaded web requests.

## Main routes

- `/` and `/login` – login screen (presentation/demo UI)
- `/dashboard` – operational dashboard
- `/predict` – shipment delay prediction
- `/forecast` – demand forecast
- `/inventory` – inventory management
- `/suppliers` – supplier risk analytics
- `/digital_twin` – scenario simulator
- `/docs` – interactive API documentation
- `/health` – deployment health check

## Notes

- The delay model is trained from `Dataset/shipment_delay_cleaned.csv` by `python train_model.py` and saved to `saved_models/delay_model.pkl`.
- Demand forecasting uses the built-in statistical fallback when no separately trained demand model is present.
- Login and registration screens are demo presentation pages; production authentication and authorization must be added before exposing private business data.
- The supplied CSV is historical sample data. Dashboard shipment trends use the latest date present in that dataset so the sample chart remains populated.
