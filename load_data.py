# load_data.py
import pandas as pd
from database import SessionLocal
from crud import bulk_insert_shipments_from_df

db = SessionLocal()
df = pd.read_csv('dataset/shipment_delay_cleaned.csv')
inserted = bulk_insert_shipments_from_df(db, df)
print(f"Inserted {inserted} shipments")
db.close()