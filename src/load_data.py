import pandas as pd
from pathlib import Path

# Project root directory

BASE_DIR = Path("D:/Myprojects/CRM-LIFECYCLE/src/load_data.py").resolve().parent.parent

# Raw data directory

DATA_DIR = BASE_DIR / "data" / "raw"

# Load all CSV files

leads = pd.read_csv(DATA_DIR / "leads.csv")
activities = pd.read_csv(DATA_DIR / "activities.csv")
opportunities = pd.read_csv(DATA_DIR / "opportunities.csv")
orders = pd.read_csv(DATA_DIR / "orders.csv")
tickets = pd.read_csv(DATA_DIR / "tickets.csv")

# Store all DataFrames in one dictionary

data = {
"leads": leads,
"activities": activities,
"opportunities": opportunities,
"orders": orders,
"tickets": tickets
}

# Display basic information

for name, df in data.items():
    print(f"\n{name.upper()}")
    print("Shape:", df.shape)
    print(df.head())
