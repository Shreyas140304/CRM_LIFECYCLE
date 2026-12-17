-- CRM Lifecycle ETL: SQLite schema
-- Run this schema before loading the cleaned CSV files.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS leads (
    lead_id TEXT PRIMARY KEY,
    first_name TEXT,
    last_name TEXT,
    email TEXT,
    phone TEXT,
    company TEXT,
    industry TEXT,
    company_size INTEGER,
    country TEXT,
    lead_status TEXT,
    source TEXT,
    created_date DATE,
    owner TEXT
);

CREATE TABLE IF NOT EXISTS activities (
    activity_id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    activity_type TEXT,
    activity_date DATE,
    FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
);

CREATE TABLE IF NOT EXISTS opportunities (
    opp_id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    stage TEXT,
    amount REAL,
    close_date DATE,
    FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    amount REAL,
    order_date DATE,
    contract_end_date DATE,
    FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    opened_date DATE,
    status TEXT,
    severity TEXT,
    FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
);


