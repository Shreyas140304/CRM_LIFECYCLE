
import sqlite3
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_PATH = BASE_DIR / "data" / "crm.db"


def load_table(conn, filename, table_name, columns):
    file_path = PROCESSED_DIR / filename
    df = pd.read_csv(file_path)

    # Keep only columns that belong in the database table
    df = df[columns]

    df.to_sql(table_name, conn, if_exists="append", index=False)

    print(f"{table_name}: {len(df)} rows loaded")

def main():
    conn = sqlite3.connect(DB_PATH)

    try:
        # Enable foreign key checks
        conn.execute("PRAGMA foreign_keys = ON")

        # Clear old records in child tables first
        conn.execute("DELETE FROM activities")
        conn.execute("DELETE FROM opportunities")
        conn.execute("DELETE FROM orders")
        conn.execute("DELETE FROM tickets")
        conn.execute("DELETE FROM leads")

        # Load parent table first
        load_table(
            conn,
            "cleaned_leads.csv",
            "leads",
            [
                "lead_id", "first_name", "last_name", "email",
                "phone", "company", "industry", "company_size",
                "country", "lead_status", "source", "created_date", "owner"
            ]
        )

        # Load child tables
        load_table(conn, "cleaned_activities.csv", "activities",
                    ["activity_id", "lead_id", "activity_type", "activity_date"])

        load_table(conn, "cleaned_opportunities.csv", "opportunities",
                    ["opp_id", "lead_id", "stage", "amount", "close_date"])

        load_table(conn, "cleaned_orders.csv", "orders",
                    ["order_id", "lead_id", "amount", "order_date", "contract_end_date"])

        load_table(conn, "cleaned_tickets.csv", "tickets",
                    ["ticket_id", "lead_id", "opened_date", "status", "severity"])

        conn.commit()
        print("\nAll tables loaded successfully!")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
