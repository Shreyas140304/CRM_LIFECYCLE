# Design Decisions and Assumptions

## 1. Reference Date
- Fixed reference date: November 16, 2026.
- Used to calculate renewal windows, onboarding windows, and activity eligibility.
- A fixed date ensures reproducible results.

## 2. Lead Deduplication
- Email is used as the primary identifier for matching duplicate leads.
- Emails are trimmed and converted to lowercase.
- The earliest-created record is retained as the canonical lead.
- Child records are reconnected using the lead ID mapping.
- Leads without valid email addresses are retained separately.

## 3. Data Cleaning
- Emails are validated and standardized.
- Phone numbers are normalized to digits and optional leading plus signs.
- Amounts are converted into numeric values.
- Dates are standardized.
- Invalid records, duplicate records, and orphan references are quarantined with rejection reasons.

## 4. Lead Scoring
Activity weights:

| Activity | Score |
|---|---:|
| Web visit | 1 |
| Email open | 2 |
| Form submit | 5 |
| Call | 5 |
| Meeting | 8 |
| Demo request | 10 |

Only activities dated on or before November 16, 2026 are considered.

## 5. Lifecycle Classification
- SQL: Score >= 15.
- MQL: Score between 5 and 14.
- Nurture: Score below 5.
- Customers are identified using at least one order.
- Renewal window: Contracts ending within the next 30 days.
- Onboarding window: Orders placed within the previous 30 days.

## 6. Classification Precedence
1. Disqualified
2. Win-back
3. Service Attention
4. Renewal
5. Onboarding
6. Existing Customer
7. Opportunity
8. SQL
9. MQL
10. Nurture

The first matching rule determines the lifecycle stage.

## 7. Team Routing
- Opportunity leads with company size below 500: Inside Sales.
- Opportunity leads with company size of 500 or more: Enterprise Sales.
- Missing company size defaults to Inside Sales.
- Other lifecycle stages are routed according to lifecycle_design.md.

## 8. Database and Pipeline
- SQLite is used as the relational warehouse.
- Foreign keys maintain relationships between leads and child records.
- The pipeline reloads data in dependency order.
- The pipeline logs execution status, row counts, and failures.
- Windows Task Scheduler is configured for nightly execution.

## 9. Known Assumptions and Limitations
- A Closed Won opportunity without an order does not independently establish customer status.
- Customer lifetime value is approximated using the sum of recorded order amounts.
- Lead scoring weights and lifecycle thresholds are initial business assumptions and may require adjustment.
- Priority assignments are initial routing assumptions and should be reviewed with business stakeholders.
- Country normalization should be validated against a standard country reference list.