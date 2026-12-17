
import sqlite3
import pandas as pd
from pathlib import Path


# --------------------------------------------------
# 1. PATHS AND CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "data" / "crm.db"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

REFERENCE_DATE = pd.Timestamp("2026-11-16")


# Points assigned to each activity
ACTIVITY_WEIGHTS = {
    "web_visit": 1,
    "email_open": 2,
    "form_submit": 5,
    "call": 5,
    "meeting": 8,
    "demo_request": 10
}
# ACTIVITY_WEIGHTS = {
#     "web_visit": 1,
#     "email_open": 0,    # Or 1 (avoids bot/Apple Mail inflation)
#     "form_submit": 5,
#     "call": 5,
#     "meeting": 10,
#     "demo_request": 15  # Instantly qualifies as an SQL
# }


# --------------------------------------------------
# 2. CALCULATE LEAD SCORES
# --------------------------------------------------

def calculate_lead_scores():

    conn = sqlite3.connect(DB_PATH)

    leads = pd.read_sql_query(
        "SELECT lead_id FROM leads", conn
    )

    activities = pd.read_sql_query(
        "SELECT lead_id, activity_type FROM activities", conn
    )

    conn.close()

    # Assign points to each activity
    activities["score"] = activities["activity_type"].map(
        ACTIVITY_WEIGHTS
    )

    # Calculate total score for each lead
    lead_scores = (
        activities.groupby("lead_id")["score"]
        .sum()
        .reset_index()
    )

    lead_scores.rename(
        columns={"score": "lead_score"},
        inplace=True
    )

    # Include leads without activities
    lead_scores = leads.merge(
        lead_scores,
        on="lead_id",
        how="left"
    )

    lead_scores["lead_score"] = (
        lead_scores["lead_score"]
        .fillna(0)
        .astype(int)
    )

    return lead_scores


# --------------------------------------------------
# 3. FETCH CRM DATA
# --------------------------------------------------

def get_lead_data():

    conn = sqlite3.connect(DB_PATH)

    leads = pd.read_sql_query(
        "SELECT * FROM leads", conn
    )

    opportunities = pd.read_sql_query(
        "SELECT * FROM opportunities", conn
    )

    orders = pd.read_sql_query(
        "SELECT * FROM orders", conn
    )

    tickets = pd.read_sql_query(
        "SELECT * FROM tickets", conn
    )

    conn.close()

    return leads, opportunities, orders, tickets


# --------------------------------------------------
# 4. COMBINE LEADS WITH THEIR SCORES
# --------------------------------------------------

def prepare_lead_data():

    leads, opportunities, orders, tickets = get_lead_data()

    scores = calculate_lead_scores()

    leads = leads.merge(
        scores,
        on="lead_id",
        how="left"
    )

    return leads, opportunities, orders, tickets


# --------------------------------------------------
# 5. IDENTIFY LEAD INDICATORS
# --------------------------------------------------

def get_lead_indicators(opportunities, orders, tickets):

    # Leads who have at least one order
    customer_ids = set(orders["lead_id"].dropna())

    # Open opportunities
    open_stages = [
        "Qualification",
        "Proposal",
        "Negotiation"
    ]

    open_opportunity_ids = set(
        opportunities[
            opportunities["stage"].isin(open_stages)
        ]["lead_id"].dropna()
    )

    # Closed-lost opportunities
    lost_opportunity_ids = set(
        opportunities[
            opportunities["stage"] == "Closed Lost"
        ]["lead_id"].dropna()
    )

    # Active support tickets
    active_ticket_statuses = [
        "Open",
        "Pending",
        "Escalated"
    ]

    service_ids = set(
        tickets[
            tickets["status"].isin(active_ticket_statuses)
        ]["lead_id"].dropna()
    )

    return (
        customer_ids,
        open_opportunity_ids,
        lost_opportunity_ids,
        service_ids
    )


# --------------------------------------------------
# 6. IDENTIFY RENEWAL AND ONBOARDING LEADS
# --------------------------------------------------

def get_renewal_and_onboarding_ids(orders):

    # Convert date columns into datetime format
    orders["contract_end_date"] = pd.to_datetime(
        orders["contract_end_date"],
        errors="coerce"
    )

    orders["order_date"] = pd.to_datetime(
        orders["order_date"],
        errors="coerce"
    )

    # Renewal: contract ending within the next 30 days
    renewal_ids = set(
        orders[
            (orders["contract_end_date"] >= REFERENCE_DATE) &
            (orders["contract_end_date"] <=
             REFERENCE_DATE + pd.Timedelta(days=30))
        ]["lead_id"].dropna()
    )

    # Onboarding: order placed within the last 30 days
    onboarding_ids = set(
        orders[
            (orders["order_date"] >=
             REFERENCE_DATE - pd.Timedelta(days=30)) &
            (orders["order_date"] <= REFERENCE_DATE)
        ]["lead_id"].dropna()
    )

    return renewal_ids, onboarding_ids


# --------------------------------------------------
# 7. CLASSIFY INDIVIDUAL LEADS
# --------------------------------------------------

def classify_lead(row, indicators, renewal_ids, onboarding_ids):

    if isinstance(indicators, dict):
        customer_ids = indicators.get("customer_ids", set())
        open_ids = indicators.get(
            "open_opportunity_ids",
            indicators.get("open_opportunity", set())
        )
        lost_ids = indicators.get("lost_opportunity_ids", set())
        service_ids = indicators.get("service_ids", set())
    else:
        customer_ids, open_ids, lost_ids, service_ids = indicators

    lead_id = row.get("lead_id")
    status = str(row["lead_status"]).strip().lower()
    score = row["lead_score"]

    # 1. Disqualified
    if status == "disqualified":
        return (
            "Disqualified",
            "Reactivation",
            "Low",
            "Lead status is Disqualified"
        )

    # 2. Win-back
    if status == "lost" or lead_id in lost_ids:
        return (
            "Win-back",
            "Win-back",
            "Medium",
            "Lead or opportunity was previously lost"
        )

    # 3. Service Attention
    if lead_id in service_ids:
        return (
            "Service Attention",
            "Service",
            "High",
            "Lead has an unresolved support ticket"
        )

    # 4. Renewal
    if lead_id in renewal_ids:
        return (
            "Renewal",
            "Renewals",
            "High",
            "Contract ends within the next 30 days"
        )

    # 5. Onboarding
    if lead_id in onboarding_ids:
        return (
            "Onboarding",
            "Customer Success",
            "High",
            "Customer placed an order within the last 30 days"
        )

    # 6. Existing Customer
    if lead_id in customer_ids:
        return (
            "Existing Customer",
            "Account Management",
            "Medium",
            "Lead has at least one order"
        )

    # 7. Opportunity
    if lead_id in open_ids:

        if pd.notna(row["company_size"]) and row["company_size"] >= 500:
            team = "Enterprise Sales"
        else:
            team = "Inside Sales"

        return (
            "Opportunity",
            team,
            "High",
            "Lead has an active sales opportunity"
        )

    # 8. SQL
    if score >= 15:
        return (
            "SQL",
            "Inside Sales",
            "High",
            "Lead activity score is 15 or higher"
        )

    # 9. MQL
    if score >= 5:
        return (
            "MQL",
            "Marketing Nurture",
            "Medium",
            "Lead activity score is between 5 and 14"
        )

    # 10. Nurture
    return (
        "Nurture",
        "Marketing Nurture",
        "Low",
        "Lead activity score is below 5"
    )


# --------------------------------------------------
# 8. CLASSIFY ALL LEADS
# --------------------------------------------------

def classify_all_leads():

    leads, opportunities, orders, tickets = prepare_lead_data()

    indicators = get_lead_indicators(
        opportunities,
        orders,
        tickets
    )

    renewal_ids, onboarding_ids = get_renewal_and_onboarding_ids(
        orders
    )

    # Apply classification to every lead
    results = leads.apply(
        lambda row: classify_lead(
            row,
            indicators,
            renewal_ids,
            onboarding_ids
        ),
        axis=1
    )

    leads[
        ["lifecycle_stage", "assigned_team", "priority", "reason"]
    ] = pd.DataFrame(
        results.tolist(),
        index=leads.index
    )

    return leads

# --------------------------------------------------
# 9. CREATE SEPEARATE CSV'S FOR EACH TEAM
# --------------------------------------------------

def generate_team_queues(classified_leads):

    QUEUE_DIR = BASE_DIR / "output" / "queues"
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)

    # Get unique team names
    teams = classified_leads["assigned_team"].unique()

    for team in teams:
        # Get only those leads who are match to the team name
        team_queue = classified_leads[classified_leads["assigned_team"]==team]

        filename = team.replace(" ","_") + ".csv"

        team_queue.to_csv(QUEUE_DIR/filename,index = False)

        print(f"{team}: {len(team_queue)} leads saved ")
# --------------------------------------------------
# 10. SAVE CLASSIFIED LEADS AND DISPLAY SUMMARY
# --------------------------------------------------

def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    classified_leads = classify_all_leads()

    output_path = OUTPUT_DIR / "classified_leads.csv"

    classified_leads.to_csv(
        output_path,
        index=False
    )
    conn = sqlite3.connect(DB_PATH)
    classified_leads.to_sql(
        "classified_leads",
        conn,
        if_exists="replace",
        index=False
    )

    conn.close()

    print("Classified leads table loaded into database!")
    generate_team_queues(classified_leads)

    print("\nTotal classified leads:", len(classified_leads))

    print("\nLifecycle stage distribution:")
    print(
        classified_leads["lifecycle_stage"]
        .value_counts()
    )

    print("\nTeam workload:")
    print(
        classified_leads["assigned_team"]
        .value_counts()
    )

    print("\nPriority distribution:")
    print(
        classified_leads["priority"]
        .value_counts()
    )

    print("\nSample classified leads:")
    print(
        classified_leads[
            [
                "lead_id",
                "lead_score",
                "lifecycle_stage",
                "assigned_team",
                "priority",
                "reason"
            ]
        ].head(10)
    )

    print("\nSaved to:", output_path)


if __name__ == "__main__":
    main()
