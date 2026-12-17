# CRM Lifecycle Design and Routing Rules

## 1. Objective

The objective is to classify every clean lead into exactly one lifecycle stage and assign it to exactly one responsible team.

The pipeline uses the fixed reference date **November 16, 2026** to ensure reproducible results.

## 2. Lifecycle Stages and Entry Conditions

| Lifecycle Stage | Entry Condition |
|---|---|
| Disqualified | Lead status is `Disqualified`. |
| Win-back | Lead status is `Lost` or opportunity stage is `Closed Lost`. |
| Service Attention | Lead has an open, pending, or escalated support ticket. |
| Renewal | Customer's contract end date falls within the next 30 days. |
| Onboarding | Customer has placed an order within the last 30 days. |
| Existing Customer | Lead has at least one order but does not qualify for a higher-priority customer stage. |
| Opportunity | Lead has an open opportunity: Qualification, Proposal, or Negotiation. |
| SQL | No order or open opportunity, and activity score is 15 or higher. |
| MQL | No order or open opportunity, and activity score is between 5 and 14. |
| Nurture | Remaining leads that do not match another stage. |

## 3. Team Assignment

| Lifecycle Stage | Assigned Team |
|---|---|
| Disqualified | Reactivation |
| Win-back | Win-back |
| Service Attention | Service |
| Renewal | Renewals |
| Onboarding | Customer Success (Onboarding) |
| Existing Customer | Account Management |
| Opportunity | Inside Sales or Enterprise Sales |
| SQL | Inside Sales |
| MQL | Marketing Nurture |
| Nurture | Marketing Nurture |

### Opportunity Routing

Company size determines the team for open opportunities:

- Company size below 500 employees: Inside Sales.
- Company size of 500 or more employees: Enterprise Sales.
- Missing company size: Inside Sales.

## 4. Lead Scoring

Activity points are assigned as follows:

| Activity Type | Points |
|---|---:|
| web_visit | 1 |
| email_open | 2 |
| form_submit | 5 |
| call | 5 |
| meeting | 8 |
| demo_request | 10 |

Only activities dated on or before November 16, 2026 are considered.

### Score Thresholds

- SQL: Score >= 15
- MQL: Score >= 5 and below 15
- Nurture: Score below 5

Higher scores indicate stronger engagement and greater sales interest.

## 5. Conflict Resolution and Priority

A lead may satisfy multiple conditions. The following precedence determines its single final lifecycle stage:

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

The first matching condition determines the final stage and team.

## 6. Assumptions

1. November 16, 2026 is the reference date for all date-based rules.
2. The renewal window is defined as the next 30 days.
3. Onboarding is assumed to last 30 days from the order date.
4. Company size of 500 employees is the Enterprise Sales threshold.
5. Missing company size defaults to Inside Sales.
6. Activity scores and their weights are initial business assumptions and may be adjusted.
7. A lead with at least one order is considered a customer.
8. Disqualified leads are routed to Reactivation so every clean lead receives a team.

## 7. Questions to Confirm

1. Are the 30-day renewal and onboarding windows correct?
2. Are the proposed activity weights and SQL/MQL thresholds appropriate?
3. Should disqualified leads be assigned to Reactivation or excluded from active work queues?
4. Should a Closed Won opportunity without an order be treated as a customer or remain outside the customer lifecycle?

