
import pandas as pd
import re
from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

REFERENCE_DATE = pd.Timestamp("2026-11-16")

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# COMMON CLEANING FUNCTIONS
# --------------------------------------------------

def clean_email(value):
    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    pattern = r"^[\w.+-]+@[\w-]+\.[\w.-]+$"

    return value if re.match(pattern, value) else None


def clean_phone(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    value = re.sub(r"[^\d+]", "", value)

    if value.startswith("+"):
        digits = value[1:]
    else:
        digits = value

    if digits.isdigit() and 7 <= len(digits) <= 15:
        return value

    return None


def clean_amount(series):
    if not isinstance(series, pd.Series):
        series = pd.Series([series])
    series = (
        series.astype("string")
        .str.replace(r"[$,]", "", regex=True)
        .str.strip()
    )

    return pd.to_numeric(series, errors="coerce")


def clean_date(series):
    return pd.to_datetime(
        series,
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )


def clean_country(value):

    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    country_mapping = {
        "india": "India",
        "in": "India",

        "usa": "United States",
        "us": "United States",
        "united states": "United States",

        "uk": "United Kingdom",
        "united kingdom": "United Kingdom",

        "germany": "Germany",

        "uae": "United Arab Emirates"
    }

    return country_mapping.get(value, value.title())

def save_rejects(df, filename):
    df.to_csv(PROCESSED_DIR / filename, index=False)


# --------------------------------------------------
# 1. CLEAN LEADS
# --------------------------------------------------

def clean_leads():

    leads = pd.read_csv(
        RAW_DIR / "leads.csv",
        dtype={"lead_id": "string"}
    )

    leads["lead_id"] = leads["lead_id"].str.strip()

    # Clean email and phone
    leads["email"] = leads["email"].apply(clean_email)
    leads["phone"] = leads["phone"].apply(clean_phone)
    leads["country"] = leads["country"].apply(clean_country)

    # Standardize text columns
    text_columns = [
        "first_name", "last_name", "company",
        "industry", "country", "lead_status",
        "source", "owner"
    ]

    for column in text_columns:
        leads[column] = (
            leads[column]
            .astype("string")
            .str.strip()
        )
    
    for column in ["first_name", "last_name",
                   "country", "lead_status"]:
        leads[column] = leads[column].str.title()

    print(leads["country"].value_counts(dropna=False))
    
    # Clean numeric and date columns
    leads["company_size"] = pd.to_numeric(
        leads["company_size"],
        errors="coerce"
    )

    leads["created_date"] = clean_date(
        leads["created_date"]
    )

    # Reject leads missing essential fields
    invalid_mask = (
        leads["lead_id"].isna()
        | leads["lead_id"].eq("")
        | leads["created_date"].isna()
    )

    lead_rejects = leads[invalid_mask].copy()
    lead_rejects["reject_reason"] = "Missing lead ID or invalid created date"

    leads = leads[~invalid_mask].copy()

    # Sort so earliest lead becomes canonical
    leads = leads.sort_values(
        ["created_date", "lead_id"]
    )

    # Create original ID -> canonical ID mapping
    id_mapping = {}

    for _, group in leads.groupby("email", dropna=True):
        canonical_id = group.iloc[0]["lead_id"]

        for original_id in group["lead_id"]:
            id_mapping[original_id] = canonical_id

    # Leads without email remain separate
    missing_email = leads[leads["email"].isna()]

    for lead_id in missing_email["lead_id"]:
        id_mapping[lead_id] = lead_id

    # Identify duplicate email records
    duplicate_mask = (
        leads["email"].notna()
        & leads.duplicated(subset=["email"], keep="first")
    )

    duplicate_leads = leads[duplicate_mask].copy()
    duplicate_leads["reject_reason"] = "Duplicate email - merged into canonical lead"

    # Keep one record per valid email.
    # Keep all records without an email.
    leads_with_email = leads[leads["email"].notna()]
    leads_without_email = leads[leads["email"].isna()]

    leads = pd.concat([
        leads_with_email.drop_duplicates(
            subset=["email"],
            keep="first"
        ),
        leads_without_email
    ])

    leads = leads.sort_values("lead_id").reset_index(drop=True)

    # Save mapping
    lead_id_map = pd.DataFrame(
        id_mapping.items(),
        columns=["original_lead_id", "canonical_lead_id"]
    )

    lead_id_map.to_csv(
        PROCESSED_DIR / "lead_id_map.csv",
        index=False
    )

    save_rejects(
        pd.concat([lead_rejects, duplicate_leads], ignore_index=True),
        "lead_rejects.csv"
    )

    leads.to_csv(
        PROCESSED_DIR / "cleaned_leads.csv",
        index=False
    )

    return leads, id_mapping


# --------------------------------------------------
# 2. CLEAN ACTIVITIES
# --------------------------------------------------

def clean_activities(id_mapping):

    activities = pd.read_csv(
        RAW_DIR / "activities.csv",
        dtype={"lead_id": "string"}
    )

    rejects = []

    # Remove duplicate activity IDs
    duplicate_mask = activities.duplicated(
        subset=["activity_id"],
        keep="first"
    )

    duplicate_rejects = activities[duplicate_mask].copy()
    duplicate_rejects["reject_reason"] = "Duplicate activity ID"

    rejects.append(duplicate_rejects)

    activities = activities[~duplicate_mask].copy()

    # Preserve original lead ID and reconnect
    activities["original_lead_id"] = activities["lead_id"]

    activities["lead_id"] = (
        activities["original_lead_id"].map(id_mapping)
    )

    orphan_mask = activities["lead_id"].isna()

    orphan_rejects = activities[orphan_mask].copy()
    orphan_rejects["reject_reason"] = "Lead ID not found"

    rejects.append(orphan_rejects)

    activities = activities[~orphan_mask].copy()

    # Clean activity fields
    activities["activity_type"] = (
        activities["activity_type"]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    activities["activity_date"] = clean_date(
        activities["activity_date"]
    )

    valid_types = {
        "web_visit", "email_open", "form_submit",
        "call", "meeting", "demo_request"
    }

    invalid_mask = (
        activities["activity_date"].isna()
        | ~activities["activity_type"].isin(valid_types)
    )

    invalid_rejects = activities[invalid_mask].copy()
    invalid_rejects["reject_reason"] = "Invalid activity date or type"

    rejects.append(invalid_rejects)

    activities = activities[~invalid_mask].copy()

    # Remove future activities
    future_mask = activities["activity_date"] > REFERENCE_DATE

    future_rejects = activities[future_mask].copy()
    future_rejects["reject_reason"] = "Future activity date"

    rejects.append(future_rejects)

    activities = activities[~future_mask].copy()

    activities.to_csv(
        PROCESSED_DIR / "cleaned_activities.csv",
        index=False
    )

    save_rejects(
        pd.concat(rejects, ignore_index=True),
        "activity_rejects.csv"
    )

    return activities


# --------------------------------------------------
# 3. CLEAN OPPORTUNITIES
# --------------------------------------------------

def clean_opportunities(id_mapping):

    opportunities = pd.read_csv(
        RAW_DIR / "opportunities.csv",
        dtype={"lead_id": "string"}
    )

    rejects = []

    duplicate_mask = opportunities.duplicated(
        subset=["opp_id"],
        keep="first"
    )

    duplicate_rejects = opportunities[duplicate_mask].copy()
    duplicate_rejects["reject_reason"] = "Duplicate opportunity ID"

    rejects.append(duplicate_rejects)

    opportunities = opportunities[~duplicate_mask].copy()

    opportunities["original_lead_id"] = opportunities["lead_id"]
    opportunities["lead_id"] = opportunities["original_lead_id"].map(id_mapping)

    orphan_mask = opportunities["lead_id"].isna()

    orphan_rejects = opportunities[orphan_mask].copy()
    orphan_rejects["reject_reason"] = "Lead ID not found"

    rejects.append(orphan_rejects)

    opportunities = opportunities[~orphan_mask].copy()

    opportunities["stage"] = (
        opportunities["stage"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    opportunities["amount"] = clean_amount(
        opportunities["amount"]
    )

    opportunities["close_date"] = clean_date(
        opportunities["close_date"]
    )

    valid_stages = {
        "Qualification", "Proposal", "Negotiation",
        "Closed Won", "Closed Lost"
    }

    invalid_mask = (
        opportunities["amount"].isna()
        | opportunities["close_date"].isna()
        | ~opportunities["stage"].isin(valid_stages)
    )

    invalid_rejects = opportunities[invalid_mask].copy()
    invalid_rejects["reject_reason"] = "Invalid amount, date or stage"

    rejects.append(invalid_rejects)

    opportunities = opportunities[~invalid_mask].copy()

    opportunities.to_csv(
        PROCESSED_DIR / "cleaned_opportunities.csv",
        index=False
    )

    save_rejects(
        pd.concat(rejects, ignore_index=True),
        "opportunity_rejects.csv"
    )

    return opportunities


# --------------------------------------------------
# 4. CLEAN ORDERS
# --------------------------------------------------

def clean_orders(id_mapping):

    orders = pd.read_csv(
        RAW_DIR / "orders.csv",
        dtype={"lead_id": "string"}
    )

    rejects = []

    duplicate_mask = orders.duplicated(
        subset=["order_id"],
        keep="first"
    )

    duplicate_rejects = orders[duplicate_mask].copy()
    duplicate_rejects["reject_reason"] = "Duplicate order ID"

    rejects.append(duplicate_rejects)

    orders = orders[~duplicate_mask].copy()

    orders["original_lead_id"] = orders["lead_id"]
    orders["lead_id"] = orders["original_lead_id"].map(id_mapping)

    orphan_mask = orders["lead_id"].isna()

    orphan_rejects = orders[orphan_mask].copy()
    orphan_rejects["reject_reason"] = "Lead ID not found"

    rejects.append(orphan_rejects)

    orders = orders[~orphan_mask].copy()

    orders["amount"] = clean_amount(orders["amount"])

    orders["order_date"] = clean_date(
        orders["order_date"]
    )

    orders["contract_end_date"] = clean_date(
        orders["contract_end_date"]
    )

    invalid_mask = (
        orders["amount"].isna()
        | orders["order_date"].isna()
        | orders["contract_end_date"].isna()
    )

    invalid_rejects = orders[invalid_mask].copy()
    invalid_rejects["reject_reason"] = "Invalid amount or date"

    rejects.append(invalid_rejects)

    orders = orders[~invalid_mask].copy()

    orders.to_csv(
        PROCESSED_DIR / "cleaned_orders.csv",
        index=False
    )

    save_rejects(
        pd.concat(rejects, ignore_index=True),
        "order_rejects.csv"
    )

    return orders


# --------------------------------------------------
# 5. CLEAN TICKETS
# --------------------------------------------------

def clean_tickets(id_mapping):

    tickets = pd.read_csv(
        RAW_DIR / "tickets.csv",
        dtype={"lead_id": "string"}
    )

    rejects = []

    duplicate_mask = tickets.duplicated(
        subset=["ticket_id"],
        keep="first"
    )

    duplicate_rejects = tickets[duplicate_mask].copy()
    duplicate_rejects["reject_reason"] = "Duplicate ticket ID"

    rejects.append(duplicate_rejects)

    tickets = tickets[~duplicate_mask].copy()

    tickets["original_lead_id"] = tickets["lead_id"]
    tickets["lead_id"] = tickets["original_lead_id"].map(id_mapping)

    orphan_mask = tickets["lead_id"].isna()

    orphan_rejects = tickets[orphan_mask].copy()
    orphan_rejects["reject_reason"] = "Lead ID not found"

    rejects.append(orphan_rejects)

    tickets = tickets[~orphan_mask].copy()

    tickets["status"] = (
        tickets["status"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    tickets["severity"] = (
        tickets["severity"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    tickets["opened_date"] = clean_date(
        tickets["opened_date"]
    )

    valid_statuses = {"Open", "Pending", "Escalated", "Closed"}
    valid_severities = {"Low", "Medium", "High"}

    invalid_mask = (
        tickets["opened_date"].isna()
        | ~tickets["status"].isin(valid_statuses)
        | ~tickets["severity"].isin(valid_severities)
    )

    invalid_rejects = tickets[invalid_mask].copy()
    invalid_rejects["reject_reason"] = "Invalid date, status or severity"

    rejects.append(invalid_rejects)

    tickets = tickets[~invalid_mask].copy()

    tickets.to_csv(
        PROCESSED_DIR / "cleaned_tickets.csv",
        index=False
    )

    save_rejects(
        pd.concat(rejects, ignore_index=True),
        "ticket_rejects.csv"
    )

    return tickets


# --------------------------------------------------
# MAIN PIPELINE
# --------------------------------------------------

def main():

    print("Starting CRM data cleaning...")

    leads, id_mapping = clean_leads()

    activities = clean_activities(id_mapping)

    opportunities = clean_opportunities(id_mapping)

    orders = clean_orders(id_mapping)

    tickets = clean_tickets(id_mapping)

    print("CRM data cleaning completed.")

    print("\nCleaned record counts:")
    print("Leads:", len(leads))
    print("Activities:", len(activities))
    print("Opportunities:", len(opportunities))
    print("Orders:", len(orders))
    print("Tickets:", len(tickets))


if __name__ == "__main__":
    main()
