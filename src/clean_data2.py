import pandas as pd
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"

leads = pd.read_csv(DATA_DIR / "leads.csv")


def clean_email(email):
    if pd.isna(email):
        return None

    email = str(email).strip().lower()

    pattern = r"^[\w.+-]+@[\w-]+\.[\w.-]+$"

    if not re.match(pattern, email):
        return None

    return email

def clean_phone(phone):
    if pd.isna(phone):
        return None

    phone = str(phone).strip()

    if not phone:
        return None

    cleaned = re.sub(r"[^\d+]", "", phone)

    if cleaned.startswith("+"):
        digits = cleaned[1:]
    else:
        digits = cleaned

    if not digits.isdigit() or len(digits) < 7 or len(digits) > 15:
        return None

    return cleaned


leads["email"] = leads["email"].apply(clean_email)
leads["phone"] = leads["phone"].apply(clean_phone)

print(leads[["lead_id", "phone"]].head(10))
print(leads[["lead_id", "email"]].head(10))

# Standardize text columns
text_columns = [
    "first_name",
    "last_name",
    "company",
    "industry",
    "country",
    "lead_status",
    "source",
    "owner"
]

for col in text_columns:
    leads[col] = leads[col].astype("string").str.strip()

# Standardize casing
leads["first_name"] = leads["first_name"].str.title()
leads["last_name"] = leads["last_name"].str.title()
leads["country"] = leads["country"].str.title()
leads["lead_status"] = leads["lead_status"].str.title()

print(leads[text_columns].head(10))

leads["company_size"] = pd.to_numeric(
    leads["company_size"],
    errors="coerce"
)

print(leads[["lead_id", "company_size"]].head(10))
print("Missing company sizes:", leads["company_size"].isna().sum())

leads["created_date"] = pd.to_datetime(
    leads["created_date"],
    format="mixed",
    dayfirst=True,
    errors="coerce"
)

print(leads[["lead_id", "created_date"]].head(10))
print("Invalid or missing dates:", leads["created_date"].isna().sum())

# Sort so the earliest lead is kept
leads = leads.sort_values(
    by=["created_date", "lead_id"],
    na_position="last"
)

# Create mapping from original lead IDs to canonical lead IDs
lead_id_map = {}

for email, group in leads.dropna(subset=["email"]).groupby("email"):
    canonical_id = group.iloc[0]["lead_id"]

    for lead_id in group["lead_id"]:
        lead_id_map[lead_id] = canonical_id

# Leads without emails remain separate
for lead_id in leads.loc[leads["email"].isna(), "lead_id"]:
    lead_id_map[lead_id] = lead_id

# Remove duplicate emails, keeping the earliest record
# Separate leads with and without emails
leads_with_email = leads[leads["email"].notna()]
leads_without_email = leads[leads["email"].isna()]

# Remove duplicate emails, but retain every lead without an email
leads = pd.concat([
    leads_with_email.drop_duplicates(subset=["email"], keep="first"),
    leads_without_email
])

leads = leads.sort_values("lead_id").reset_index(drop=True)

# Save original-to-canonical ID mapping for child tables
lead_id_map = pd.DataFrame(
    lead_id_map.items(),
    columns=["original_lead_id", "canonical_lead_id"]
)

print("Leads after deduplication:", len(leads))
print("ID mappings:", len(lead_id_map))

PROCESSED_DIR = BASE_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

leads.to_csv(PROCESSED_DIR / "cleaned_leads.csv", index=False)

lead_id_map.to_csv(PROCESSED_DIR / "lead_id_map.csv", index=False)

print("Cleaned leads and ID mapping saved successfully!")

# ACTIVITIES
activities = pd.read_csv(DATA_DIR / "activities.csv")

print("Original activity count:", len(activities))
print("Duplicate activity IDs:", activities["activity_id"].duplicated().sum())

duplicate_activities = activities[
    activities["activity_id"].duplicated(keep=False)
].sort_values("activity_id")

print(duplicate_activities)

# Identify duplicate activity IDs
duplicate_mask = activities.duplicated(
    subset=["activity_id"],
    keep="first"
)

# Store duplicate records separately
duplicate_rejects = activities[duplicate_mask].copy()
duplicate_rejects["reject_reason"] = "Duplicate activity_id"

# Keep only the first occurrence
activities = activities[~duplicate_mask].copy()

print("Duplicate records rejected:", len(duplicate_rejects))
print("Remaining activities:", len(activities))

# Load the saved lead ID mapping
lead_id_map = pd.read_csv(
    PROCESSED_DIR / "lead_id_map.csv"
)

# Convert mapping into a dictionary
id_mapping = dict(zip(
    lead_id_map["original_lead_id"],
    lead_id_map["canonical_lead_id"]
))




print("Missing lead references:", activities["lead_id"].isna().sum())


# Remove duplicate activity IDs
activities = activities.drop_duplicates(
    subset=["activity_id"],
    keep="first"
)

# Preserve original lead IDs
activities["original_lead_id"] = activities["lead_id"]

# Replace old lead IDs with canonical lead IDs
# Map to canonical lead IDs
activities["lead_id"] = activities["original_lead_id"].map(id_mapping)

# Separate orphan records
orphan_activities = activities[
    activities["lead_id"].isna()
].copy()

orphan_activities["reject_reason"] = "Lead ID not found"

# Keep valid activities
activities = activities[
    activities["lead_id"].notna()
].copy()

print("Orphan activities:", len(orphan_activities))
print("Valid activities:", len(activities))

activities["activity_date"] = pd.to_datetime(
    activities["activity_date"],
    format="mixed",
    dayfirst=True,
    errors="coerce"
)

print("Invalid dates:", activities["activity_date"].isna().sum())

future_activities = activities[
    activities["activity_date"] > pd.Timestamp("2026-11-16")
]

print("Future activities:", len(future_activities))

# Identify future-dated activities
future_mask = activities["activity_date"] > pd.Timestamp("2026-11-16")

# Quarantine future records
future_rejects = activities[future_mask].copy()
future_rejects["reject_reason"] = "Future activity date"

# Keep valid activities
activities = activities[~future_mask].copy()

print("Future activities rejected:", len(future_rejects))
print("Final valid activities:", len(activities))

activities["activity_type"] = (
    activities["activity_type"]
    .astype("string")
    .str.strip()
    .str.lower()
)

print(activities["activity_type"].value_counts())

# Save processed activities
activities.to_csv(
    PROCESSED_DIR / "cleaned_activities.csv",
    index=False
)

# Combine rejected records
activity_rejects = pd.concat(
    [duplicate_rejects, orphan_activities, future_rejects],
    ignore_index=True
)

activity_rejects.to_csv(
    PROCESSED_DIR / "activity_rejects.csv",
    index=False
)

print("Cleaned activities and rejects saved!")

## Opportunities
opportunities = pd.read_csv(DATA_DIR / "opportunities.csv")

print("Original opportunities:", len(opportunities))
print("Duplicate opportunity IDs:",
      opportunities["opp_id"].duplicated().sum())

print("\nOpportunity stages:")
print(opportunities["stage"].value_counts())

print(
    opportunities[
        opportunities["opp_id"].duplicated(keep=False)
    ]
)

# Standardize stage
opportunities["stage"] = (
    opportunities["stage"].astype("string").str.strip().str.title()
)

# Clean amount: remove currency symbols and commas
opportunities["amount"] = (
    opportunities["amount"]
    .astype("string")
    .str.replace(r"[$,]", "", regex=True)
)

opportunities["amount"] = pd.to_numeric(
    opportunities["amount"], errors="coerce"
)

print("Invalid amounts:", opportunities["amount"].isna().sum())
print(opportunities["stage"].value_counts())

opportunities["close_date"] = pd.to_datetime(
    opportunities["close_date"],
    format="mixed",
    dayfirst=True,
    errors="coerce"
)

print("Invalid close dates:", opportunities["close_date"].isna().sum())

opportunities["original_lead_id"] = opportunities["lead_id"]

opportunities["lead_id"] = (
    opportunities["original_lead_id"].map(id_mapping)
)

orphan_opportunities = opportunities[
    opportunities["lead_id"].isna()
].copy()

orphan_opportunities["reject_reason"] = "Lead ID not found"

opportunities = opportunities[
    opportunities["lead_id"].notna()
].copy()

print("Orphan opportunities:", len(orphan_opportunities))
print("Valid opportunities:", len(opportunities))

opportunities.to_csv(
    PROCESSED_DIR / "cleaned_opportunities.csv",
    index=False
)

orphan_opportunities.to_csv(
    PROCESSED_DIR / "opportunity_rejects.csv",
    index=False
)

orders = pd.read_csv(DATA_DIR / "orders.csv")

print("Original orders:", len(orders))
print("Duplicate order IDs:", orders["order_id"].duplicated().sum())

print("\nOrder sample:")
print(orders.head())

print("Original orders:", len(orders))
print("Duplicate order IDs:", orders["order_id"].duplicated().sum())


orders["amount"] = (
    orders["amount"]
    .astype("string")
    .str.replace(r"[$,]", "", regex=True)
)

orders["amount"] = pd.to_numeric(
    orders["amount"], errors="coerce"
)

print("Invalid amounts:", orders["amount"].isna().sum())
print(orders["amount"].head())

orders["order_date"] = pd.to_datetime(
    orders["order_date"],
    format="mixed",
    dayfirst=True,
    errors="coerce"
)

orders["contract_end_date"] = pd.to_datetime(
    orders["contract_end_date"],
    format="mixed",
    dayfirst=True,
    errors="coerce"
)

print("Invalid order dates:", orders["order_date"].isna().sum())
print("Invalid contract dates:", orders["contract_end_date"].isna().sum())

orders["original_lead_id"] = orders["lead_id"]

orders["lead_id"] = orders["original_lead_id"].map(id_mapping)

orphan_orders = orders[orders["lead_id"].isna()].copy()
orphan_orders["reject_reason"] = "Lead ID not found"

orders = orders[orders["lead_id"].notna()].copy()

print("Orphan orders:", len(orphan_orders))
print("Valid orders:", len(orders))

print(orphan_orders[["order_id", "original_lead_id", "amount"]])

orders.to_csv(
    PROCESSED_DIR / "cleaned_orders.csv",
    index=False
)

orphan_orders.to_csv(
    PROCESSED_DIR / "order_rejects.csv",
    index=False
)

tickets = pd.read_csv(DATA_DIR / "tickets.csv")

print("Original tickets:", len(tickets))
print("Duplicate ticket IDs:", tickets["ticket_id"].duplicated().sum())

print("\nTicket sample:")
print(tickets.head())

print("Original tickets:", len(tickets))
print("Duplicate ticket IDs:", tickets["ticket_id"].duplicated().sum())

tickets["status"] = (
    tickets["status"].astype("string").str.strip().str.title()
)

tickets["severity"] = (
    tickets["severity"].astype("string").str.strip().str.title()
)

print("Ticket statuses:")
print(tickets["status"].value_counts())

print("\nTicket severities:")
print(tickets["severity"].value_counts())

tickets["opened_date"] = pd.to_datetime(
    tickets["opened_date"],
    format="mixed",
    dayfirst=True,
    errors="coerce"
)

print("Invalid opened dates:", tickets["opened_date"].isna().sum())

tickets["original_lead_id"] = tickets["lead_id"]

tickets["lead_id"] = tickets["original_lead_id"].map(id_mapping)

orphan_tickets = tickets[tickets["lead_id"].isna()].copy()
orphan_tickets["reject_reason"] = "Lead ID not found"

tickets = tickets[tickets["lead_id"].notna()].copy()

print("Orphan tickets:", len(orphan_tickets))
print("Valid tickets:", len(tickets))

print(orphan_tickets[["ticket_id", "original_lead_id", "status", "severity"]])

tickets.to_csv(
    PROCESSED_DIR / "cleaned_tickets.csv",
    index=False
)

orphan_tickets.to_csv(
    PROCESSED_DIR / "ticket_rejects.csv",
    index=False
)