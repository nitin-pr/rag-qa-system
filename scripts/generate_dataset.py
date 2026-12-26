"""Generates the synthetic company document set used by rag_pipeline.py.

Each entry below is one document: metadata + a Markdown body with real
heading structure (and a table where noted) so the chunker has something
structural to key off. Every document is first materialized as Markdown;
a subset is then additionally rendered as .docx and .pdf so the ingestion
pipeline is exercised against all three source formats. Regardless of
file type, every document carries the same plain-text metadata header:

    ---
    doc_id: ...
    title: ...
    department: ...
    sensitivity: ...
    allowed_roles: a, b, c
    last_updated: YYYY-MM-DD
    ---

rag_pipeline.py's loader parses that header identically whether it came
from a .md file, the first paragraphs of a .docx, or the first lines of
text extracted from a .pdf.

Run with: uv run python scripts/generate_dataset.py
"""

from __future__ import annotations

import pathlib

DOCS_DIR = pathlib.Path(__file__).resolve().parent.parent / "documents"

ROLES_ALL = "employee, manager, finance, hr, engineering, legal, it, exec, intern"
ROLES_STAFF = "employee, manager, finance, hr, engineering, legal, it, exec"  # excludes intern
ROLES_FINANCE_EXEC = "finance, exec"
ROLES_FINANCE_EXEC_MGR = "finance, exec, manager"
ROLES_FINANCE_EXEC_HR = "finance, exec, hr"
ROLES_HR_EXEC_MGR = "hr, exec, manager"
ROLES_ENG = "engineering, manager, exec"
ROLES_ENG_IT = "engineering, it, manager"
ROLES_ENG_IT_LEGAL_EXEC = "engineering, it, legal, exec"
ROLES_ENG_LEGAL_IT_EXEC = "engineering, legal, it, exec"
ROLES_LEGAL_EXEC = "legal, exec"
ROLES_LEGAL_EXEC_MGR = "legal, exec, manager"
ROLES_LEGAL_FINANCE_EXEC = "legal, finance, exec"
ROLES_IT_ENG_EXEC = "it, engineering, exec"
ROLES_IT_HR_EXEC = "it, hr, exec"
ROLES_IT_EXEC = "it, exec"

DOCUMENTS: list[dict] = [
    # ---------------------------------------------------------------- FINANCE
    {
        "doc_id": "finance_q3_revenue_report",
        "title": "Q3 2026 Revenue Report",
        "department": "finance",
        "sensitivity": "restricted",
        "allowed_roles": ROLES_FINANCE_EXEC,
        "last_updated": "2026-10-12",
        "format": "pdf",
        "body": """# Q3 2026 Revenue Report

## Executive Summary
Total company revenue for Q3 2026 (July-September) was **$18.4M**, up 14% quarter-over-quarter
and 22% year-over-year. Growth was driven primarily by the Enterprise segment.

## Revenue by Segment
| Segment | Q3 2026 Revenue | QoQ Growth |
|---|---|---|
| Enterprise | $11.2M | +19% |
| SMB | $5.1M | +6% |
| Self-serve | $2.1M | +9% |

## Regional Breakdown
### North America
North America contributed $12.0M, or 65% of total revenue.

### EMEA
EMEA contributed $4.3M, growing 31% QoQ on the back of two new enterprise logos.

### APAC
APAC contributed $2.1M, roughly flat versus Q2.

## Outlook
Finance projects Q4 2026 revenue of $20-21M assuming the enterprise pipeline closes as forecast.
This figure and the segment breakdown above are confidential and must not be shared outside
Finance and the executive team ahead of the public earnings release.
""",
    },
    {
        "doc_id": "finance_q4_revenue_forecast",
        "title": "Q4 2026 Revenue Forecast",
        "department": "finance",
        "sensitivity": "restricted",
        "allowed_roles": ROLES_FINANCE_EXEC,
        "last_updated": "2026-11-05",
        "format": "md",
        "body": """# Q4 2026 Revenue Forecast

## Forecast Summary
Finance forecasts Q4 2026 total revenue of **$20.6M**, a 12% increase over Q3.

## Assumptions
- Enterprise renewal rate holds at 94%
- Two new enterprise deals (combined $1.4M ARR) close in December
- No material FX headwinds in EMEA

## Segment Forecast
| Segment | Q4 Forecast | Confidence |
|---|---|---|
| Enterprise | $12.6M | High |
| SMB | $5.6M | Medium |
| Self-serve | $2.4M | High |

## Risks
The largest risk to this forecast is a slip in the enterprise deals noted above into Q1 2027,
which would reduce Q4 revenue by roughly $1.4M. This forecast is restricted to Finance and
executive leadership until the board has reviewed it.
""",
    },
    {
        "doc_id": "finance_annual_budget_2026",
        "title": "Annual Operating Budget 2026",
        "department": "finance",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_FINANCE_EXEC_MGR,
        "last_updated": "2026-01-15",
        "format": "md",
        "body": """# Annual Operating Budget 2026

## Overview
The 2026 operating budget totals $42.3M across all departments, approved by the board in
January 2026.

## Budget by Department
| Department | 2026 Budget | 2025 Actual |
|---|---|---|
| Engineering | $18.5M | $15.9M |
| Sales & Marketing | $12.1M | $10.8M |
| General & Admin | $6.2M | $5.9M |
| HR | $3.1M | $2.7M |
| Legal & Compliance | $2.4M | $2.0M |

## Headcount Plan
Engineering is budgeted to grow from 140 to 175 headcount over 2026. Managers should route
hiring requests through the standard requisition process; budget overruns above 5% per
department require CFO sign-off.

## Capital Expenditure
$1.8M is allocated for infrastructure capital expenditure, primarily data center hardware
refresh in Q2.
""",
    },
    {
        "doc_id": "finance_expense_reimbursement_policy",
        "title": "Non-Travel Expense Reimbursement Policy",
        "department": "finance",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-02-20",
        "format": "md",
        "body": """# Non-Travel Expense Reimbursement Policy

## Scope
This policy covers reimbursement for office supplies, home-office equipment, and professional
subscriptions. Travel and meal expenses are covered separately in the Travel and Expense Policy.

## Reimbursable Categories
- Home office equipment: up to $500 per employee per year
- Professional subscriptions and certifications: up to $300 per year, manager approval required
- Mobile phone stipend: $40/month for employees required to use a personal phone for work

## Submission Process
Submit receipts within 30 days of purchase through the Expense Portal. Reimbursements are
processed within 10 business days of approval.

## Non-Reimbursable Items
Personal entertainment, gym memberships, and alcohol are never reimbursable under this policy.
""",
    },
    {
        "doc_id": "finance_vendor_payment_procedures",
        "title": "Vendor Payment Procedures",
        "department": "finance",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_FINANCE_EXEC,
        "last_updated": "2026-03-09",
        "format": "md",
        "body": """# Vendor Payment Procedures

## Payment Terms
Standard vendor payment terms are net-30 from invoice receipt. Net-15 terms require VP Finance
approval.

## Approval Thresholds
| Invoice Amount | Required Approver |
|---|---|
| Under $5,000 | Finance Manager |
| $5,000 - $50,000 | VP Finance |
| Over $50,000 | CFO |

## Three-Way Match
All invoices over $1,000 require a three-way match between the purchase order, the goods
receipt, and the invoice before payment is released.

## Fraud Controls
Bank detail changes on an existing vendor require a verbal callback to a known contact number
on file, never the number listed on the change request itself.
""",
    },
    {
        "doc_id": "finance_payroll_processing_guide",
        "title": "Payroll Processing Guide",
        "department": "finance",
        "sensitivity": "restricted",
        "allowed_roles": ROLES_FINANCE_EXEC_HR,
        "last_updated": "2026-01-30",
        "format": "md",
        "body": """# Payroll Processing Guide

## Payroll Calendar
Payroll runs on the 1st and 15th of each month. Changes to an employee's pay must be submitted
to Finance at least 5 business days before the run.

## Off-Cycle Payments
Off-cycle payments (bonuses, severance, corrections) require sign-off from both the HR partner
and the Finance payroll lead.

## Data Handling
Payroll data, including individual compensation figures, is classified restricted and must
never be exported outside the payroll system without encryption.

## Tax Withholding
Withholding elections are managed in the HR system and synced to payroll nightly. Discrepancies
must be resolved before the next run date.
""",
    },
    {
        "doc_id": "finance_investment_portfolio_summary",
        "title": "Corporate Investment Portfolio Summary",
        "department": "finance",
        "sensitivity": "restricted",
        "allowed_roles": ROLES_FINANCE_EXEC,
        "last_updated": "2026-09-30",
        "format": "md",
        "body": """# Corporate Investment Portfolio Summary

## Portfolio Overview
The company holds $24.6M in short-term investments as of September 30, 2026, split across
money market funds (60%) and short-duration treasury bonds (40%).

## Yield
The blended portfolio yield is currently 4.3% annualized.

## Liquidity Policy
At least $8M must remain in instruments redeemable within 5 business days to cover operating
cash needs. This figure is reviewed quarterly by the CFO.

## Access
Portfolio composition and balances are restricted to Finance leadership and the executive
team; they are not disclosed company-wide.
""",
    },
    {
        "doc_id": "finance_tax_filing_procedures",
        "title": "Corporate Tax Filing Procedures",
        "department": "finance",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_FINANCE_EXEC,
        "last_updated": "2026-04-01",
        "format": "md",
        "body": """# Corporate Tax Filing Procedures

## Filing Calendar
Federal estimated tax payments are due quarterly: April 15, June 15, September 15, and
January 15.

## Responsible Parties
The external tax firm prepares filings; the Finance tax lead reviews and the CFO signs before
submission.

## Recordkeeping
Supporting documentation for each filing must be retained for 7 years per the Data Retention
Policy.

## State Nexus
Finance reviews state nexus exposure annually as new states open hiring, since payroll
headcount in a new state can trigger franchise tax obligations.
""",
    },
    # --------------------------------------------------------------------- HR
    {
        "doc_id": "hr_travel_policy",
        "title": "Travel and Expense Policy",
        "department": "hr",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-05-10",
        "format": "md",
        "body": """# Travel and Expense Policy

## Travel Policy

### Booking
All flights and hotels must be booked through the corporate travel portal. Economy class is
standard for flights under 6 hours; premium economy is permitted for longer flights.

### Meals
Employees can claim up to $75 per day for meals while travelling on company business. Alcohol
is not reimbursable. Meals with clients may be claimed separately under client entertainment,
up to $150 per person.

### Ground Transportation
Rideshare and taxi expenses are reimbursable for business travel. Personal vehicle mileage is
reimbursed at the current IRS standard rate.

### Approval
Trips over $2,000 in total estimated cost require manager pre-approval before booking.
""",
    },
    {
        "doc_id": "hr_employee_handbook",
        "title": "Employee Handbook",
        "department": "hr",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-01-05",
        "format": "docx",
        "body": """# Employee Handbook

## Working Hours
Standard working hours are 9am-6pm local time, with flexible start times between 8am and 10am.

## Code of Conduct
Employees are expected to treat colleagues, customers and partners with respect. Harassment
of any kind is grounds for immediate disciplinary action.

## Equipment
New employees receive a laptop and standard peripherals within their first week. IT equipment
remains company property and must be returned upon departure.

## Probation Period
New hires serve a 90-day probation period, during which either party may end employment with
two weeks' notice.
""",
    },
    {
        "doc_id": "hr_leave_policy",
        "title": "Leave and Time Off Policy",
        "department": "hr",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-01-05",
        "format": "md",
        "body": """# Leave and Time Off Policy

## Paid Time Off
Employees accrue 20 days of PTO per year, accrued monthly. Unused PTO up to 5 days carries
over into the next calendar year.

## Sick Leave
Sick leave is unlimited and does not require a doctor's note for absences under 3 consecutive
days.

## Parental Leave
Primary caregivers receive 16 weeks of paid parental leave; secondary caregivers receive 6
weeks, both at full pay.

## Bereavement Leave
Employees may take up to 5 paid days for the loss of an immediate family member.
""",
    },
    {
        "doc_id": "hr_compensation_bands_2026",
        "title": "2026 Compensation Bands",
        "department": "hr",
        "sensitivity": "restricted",
        "allowed_roles": ROLES_HR_EXEC_MGR,
        "last_updated": "2026-01-20",
        "format": "md",
        "body": """# 2026 Compensation Bands

## Engineering Bands
| Level | Title | Base Salary Range |
|---|---|---|
| L3 | Software Engineer II | $110,000 - $135,000 |
| L4 | Senior Software Engineer | $140,000 - $175,000 |
| L5 | Staff Software Engineer | $180,000 - $220,000 |

## Sales Bands
| Level | Title | Base Salary Range |
|---|---|---|
| S2 | Account Executive | $90,000 - $110,000 |
| S3 | Senior Account Executive | $115,000 - $140,000 |

## Equity Guidelines
Equity grants are determined by level and performance rating, reviewed annually in January.
Compensation bands are restricted to HR, managers making offers, and executive leadership.
""",
    },
    {
        "doc_id": "hr_recruitment_process",
        "title": "Recruitment and Hiring Process",
        "department": "hr",
        "sensitivity": "internal",
        "allowed_roles": "hr, manager, exec",
        "last_updated": "2026-02-12",
        "format": "md",
        "body": """# Recruitment and Hiring Process

## Requisition Approval
All open roles require a signed requisition approved by the hiring manager and department VP
before recruiting begins.

## Interview Loop
Standard interview loops consist of a recruiter screen, a hiring manager interview, two to
three panel interviews, and a final debrief.

## Offer Approval
Offers above the top of the posted compensation band require VP and HR Business Partner
sign-off before being extended.

## Background Checks
All offers are contingent on a clean background check, completed before the start date.
""",
    },
    {
        "doc_id": "hr_performance_review_guide",
        "title": "Performance Review Guide",
        "department": "hr",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-06-01",
        "format": "md",
        "body": """# Performance Review Guide

## Review Cycle
Formal performance reviews run twice a year, in June and December.

## Rating Scale
Employees are rated on a 5-point scale: Significantly Exceeds, Exceeds, Meets, Partially Meets,
and Does Not Meet expectations.

## Self-Assessment
Employees complete a self-assessment one week before the manager review is due.

## Calibration
Manager ratings are calibrated across each department before being finalized, to ensure
consistency across teams.
""",
    },
    {
        "doc_id": "hr_benefits_enrollment_guide",
        "title": "Benefits Enrollment Guide",
        "department": "hr",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-10-01",
        "format": "md",
        "body": """# Benefits Enrollment Guide

## Open Enrollment
Open enrollment runs for two weeks in November each year. Elections made during this window
take effect January 1.

## Health Plans
Three medical plan tiers are offered: HDHP with HSA, PPO Standard, and PPO Plus. The company
covers 80% of the employee premium and 60% of dependent premiums.

## Retirement
The 401(k) plan matches 100% of the first 4% of salary contributed, vesting immediately.

## Qualifying Life Events
Outside open enrollment, benefits elections may only be changed within 30 days of a qualifying
life event such as marriage, birth, or loss of other coverage.
""",
    },
    {
        "doc_id": "hr_disciplinary_action_procedure",
        "title": "Disciplinary Action Procedure",
        "department": "hr",
        "sensitivity": "confidential",
        "allowed_roles": "hr, exec, manager",
        "last_updated": "2026-03-15",
        "format": "md",
        "body": """# Disciplinary Action Procedure

## Progressive Discipline
Standard progressive discipline follows verbal warning, written warning, final written warning,
and termination, documented by HR at each step.

## Immediate Termination Grounds
Theft, harassment, falsification of records, and safety violations may bypass progressive
discipline with HR and Legal review.

## Documentation
Every disciplinary conversation must be documented in the HR case system within 24 hours by
the manager involved.

## Confidentiality
Disciplinary case details are confidential to HR, the manager involved, and executive
leadership, and must not be discussed with uninvolved staff.
""",
    },
    {
        "doc_id": "hr_remote_work_policy",
        "title": "Remote Work Policy",
        "department": "hr",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-07-22",
        "format": "md",
        "body": """# Remote Work Policy

## Eligibility
Roles classified as remote-eligible may work from anywhere within their home country, subject
to manager approval.

## Equipment and Expenses
Remote employees receive a one-time $400 home office stipend, covered under the Non-Travel
Expense Reimbursement Policy.

## Security Requirements
Remote work requires company VPN for access to internal systems and full-disk encryption on
all company devices, per the IT Acceptable Use Policy.

## Core Hours
Remote employees must be reachable during core hours of 10am-3pm in their team's primary
timezone.
""",
    },
    # ------------------------------------------------------------- ENGINEERING
    {
        "doc_id": "eng_coding_standards",
        "title": "Coding Standards",
        "department": "engineering",
        "sensitivity": "internal",
        "allowed_roles": "engineering, manager, exec, intern",
        "last_updated": "2026-02-01",
        "format": "md",
        "body": """# Coding Standards

## Code Review
Every pull request requires at least one approval before merging. PRs touching authentication
or billing code require two approvals.

## Testing
New features require unit test coverage for all new logic branches; bug fixes require a
regression test reproducing the original issue.

## Style
Python code follows PEP 8 and is auto-formatted with the project's configured formatter before
commit. TypeScript code follows the shared ESLint config.

## Documentation
Public functions and API endpoints must have a docstring describing inputs, outputs, and
error conditions.
""",
    },
    {
        "doc_id": "eng_architecture_overview",
        "title": "System Architecture Overview",
        "department": "engineering",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ENG,
        "last_updated": "2026-05-18",
        "format": "md",
        "body": """# System Architecture Overview

## High-Level Components
The platform consists of a public API gateway, a set of backend microservices, an event bus,
and a shared PostgreSQL cluster with per-service schemas.

## Data Flow
Client requests hit the API gateway, which authenticates the request and routes it to the
owning service. Services communicate asynchronously via the event bus for cross-service
workflows.

## Deployment Topology
Services run as containers on Kubernetes across two regions, with active-active traffic
routing and automatic failover.

## Scaling
Stateless services autoscale on CPU and request latency; the database layer scales vertically
with read replicas added as needed.
""",
    },
    {
        "doc_id": "eng_incident_response_runbook",
        "title": "Incident Response Runbook",
        "department": "engineering",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ENG_IT,
        "last_updated": "2026-08-14",
        "format": "md",
        "body": """# Incident Response Runbook

## Severity Levels
| Severity | Definition | Response Time |
|---|---|---|
| SEV1 | Full outage or data loss | 15 minutes |
| SEV2 | Major feature degraded | 1 hour |
| SEV3 | Minor issue, workaround exists | 1 business day |

## Roles During an Incident
The on-call engineer acts as incident commander until a more senior engineer takes over.
A scribe is assigned to log the timeline in the incident channel.

## Communication
Customer-facing status updates are posted every 30 minutes during a SEV1 and every hour
during a SEV2.

## Postmortem
A blameless postmortem is required within 5 business days of any SEV1 or SEV2 incident.
""",
    },
    {
        "doc_id": "eng_api_design_guidelines",
        "title": "API Design Guidelines",
        "department": "engineering",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ENG,
        "last_updated": "2026-04-09",
        "format": "md",
        "body": """# API Design Guidelines

## Resource Naming
Endpoints use plural nouns for collections, e.g. `/invoices`, and the collection name plus an
id for a single resource, e.g. `/invoices/{id}`.

## Versioning
Breaking changes require a new API version under `/v{n}/`; additive changes may ship within
the current version.

## Pagination
List endpoints return a `next_cursor` for pagination rather than offset-based paging, to keep
results stable under concurrent writes.

## Error Format
Errors return a consistent JSON body with `error_code`, `message`, and an optional `details`
object.
""",
    },
    {
        "doc_id": "eng_oncall_rotation_policy",
        "title": "On-Call Rotation Policy",
        "department": "engineering",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ENG,
        "last_updated": "2026-03-01",
        "format": "md",
        "body": """# On-Call Rotation Policy

## Rotation Length
On-call shifts run for one week, Monday to Monday, with handoff documented in the on-call
channel.

## Compensation
Engineers receive an on-call stipend of $300 per week, plus overtime pay for after-hours
incident work exceeding 4 hours in a week.

## Escalation Path
Unacknowledged pages escalate to the secondary on-call after 10 minutes, then to the
engineering manager after a further 10 minutes.

## Opt-Out
Engineers may swap on-call weeks with teammates with manager notification; the rotation
schedule is updated in the on-call tool directly.
""",
    },
    {
        "doc_id": "eng_security_vulnerability_disclosure",
        "title": "Security Vulnerability Disclosure Procedure",
        "department": "engineering",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_ENG_IT_LEGAL_EXEC,
        "last_updated": "2026-06-20",
        "format": "md",
        "body": """# Security Vulnerability Disclosure Procedure

## Internal Reporting
Any employee discovering a security vulnerability must report it immediately to the security
channel; details must not be posted in public or customer-facing channels.

## Triage
The security team triages reports within 1 business day and assigns a severity rating using
CVSS scoring.

## Remediation SLAs
| Severity | Remediation SLA |
|---|---|
| Critical | 48 hours |
| High | 7 days |
| Medium | 30 days |

## External Disclosure
Coordinated disclosure to affected customers or the public requires sign-off from Legal and
the CTO before any communication goes out.
""",
    },
    {
        "doc_id": "eng_deployment_pipeline_guide",
        "title": "Deployment Pipeline Guide",
        "department": "engineering",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ENG_IT,
        "last_updated": "2026-07-02",
        "format": "md",
        "body": """# Deployment Pipeline Guide

## Pipeline Stages
Every merge to main triggers build, unit tests, integration tests, and a canary deploy to 5%
of production traffic before a full rollout.

## Rollback
A canary that breaches error-rate thresholds triggers an automatic rollback within 2 minutes,
with no manual action required.

## Feature Flags
New user-facing features ship behind a feature flag and are enabled gradually by cohort
rather than released to 100% of users immediately.

## Change Freeze
Deployments are frozen during the two weeks spanning the December holidays except for
emergency SEV1 fixes.
""",
    },
    {
        "doc_id": "eng_data_retention_policy",
        "title": "Engineering Data Retention Policy",
        "department": "engineering",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_ENG_LEGAL_IT_EXEC,
        "last_updated": "2026-05-30",
        "format": "md",
        "body": """# Engineering Data Retention Policy

## Application Logs
Application logs are retained for 90 days, then automatically purged.

## Customer Data
Customer data is retained for the duration of the contract plus 30 days after offboarding,
after which it is permanently deleted per the deletion runbook.

## Backups
Database backups are retained for 35 days on a rolling basis and encrypted at rest.

## Legal Holds
Data subject to a litigation hold is exempted from standard deletion schedules until Legal
releases the hold; see the Litigation Hold Procedure.
""",
    },
    # ------------------------------------------------------------------ LEGAL
    {
        "doc_id": "legal_nda_template_guidelines",
        "title": "NDA Template Usage Guidelines",
        "department": "legal",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_LEGAL_EXEC,
        "last_updated": "2026-02-14",
        "format": "md",
        "body": """# NDA Template Usage Guidelines

## Standard Mutual NDA
The standard mutual NDA template may be sent directly to prospects by Sales without Legal
review, provided no clauses are modified.

## Modified Terms
Any requested change to liability caps, term length, or governing law requires Legal review
before signature.

## Signature Authority
NDAs may be signed by any VP or above; Legal counter-signs all modified NDAs.

## Storage
Executed NDAs are stored in the contract repository and indexed by counterparty name.
""",
    },
    {
        "doc_id": "legal_contract_review_process",
        "title": "Contract Review Process",
        "department": "legal",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_LEGAL_EXEC_MGR,
        "last_updated": "2026-03-22",
        "format": "md",
        "body": """# Contract Review Process

## Intake
Contract review requests are submitted through the Legal intake form with the counterparty
name, contract value, and desired signature date.

## SLA
Standard review SLA is 5 business days; expedited review (2 business days) is available for
deals closing within the current quarter.

## Redlines
Legal redlines are tracked in the document itself; business teams may not accept Legal's
redlines on the counterparty's behalf.

## Escalation
Contracts with non-standard liability terms above $1M in exposure require General Counsel
sign-off before execution.
""",
    },
    {
        "doc_id": "legal_compliance_gdpr_policy",
        "title": "GDPR Compliance Policy",
        "department": "legal",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-01-10",
        "format": "md",
        "body": """# GDPR Compliance Policy

## Scope
This policy applies to all processing of personal data belonging to individuals in the
European Economic Area.

## Data Subject Rights
Data subjects may request access, correction, deletion, or export of their personal data.
Requests must be routed to Legal within 24 hours of receipt and fulfilled within 30 days.

## Data Minimization
Teams must collect only the personal data necessary for the stated purpose and must not
repurpose it without a documented legal basis.

## Breach Notification
A suspected personal data breach must be reported to Legal immediately; GDPR requires
notifying the relevant authority within 72 hours of the company becoming aware.
""",
    },
    {
        "doc_id": "legal_ip_assignment_policy",
        "title": "Intellectual Property Assignment Policy",
        "department": "legal",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-01-10",
        "format": "md",
        "body": """# Intellectual Property Assignment Policy

## Work-for-Hire
All work product created by employees within the scope of their employment belongs to the
company, per the IP assignment clause signed at hiring.

## Open Source Contributions
Employees must request approval before contributing to external open source projects on
company time or using company resources.

## Personal Projects
Personal projects unrelated to company business, built on personal time and equipment, are
not subject to this policy, but employees are encouraged to disclose them to avoid ambiguity.

## Patents
Patentable inventions must be disclosed to Legal within 30 days of conception so a filing
decision can be made before public disclosure.
""",
    },
    {
        "doc_id": "legal_litigation_hold_procedure",
        "title": "Litigation Hold Procedure",
        "department": "legal",
        "sensitivity": "restricted",
        "allowed_roles": ROLES_LEGAL_EXEC,
        "last_updated": "2026-04-18",
        "format": "md",
        "body": """# Litigation Hold Procedure

## Trigger
A litigation hold is issued by General Counsel whenever litigation is reasonably anticipated,
not only once a suit is filed.

## Scope of Hold
The hold notice identifies custodians and data sources subject to preservation; affected
employees must not delete relevant emails, documents, or chat history.

## IT Coordination
IT suspends automated retention/deletion jobs for in-scope data sources within 24 hours of
a hold being issued.

## Release
Only General Counsel may release a litigation hold, and only in writing to all original
recipients.
""",
    },
    {
        "doc_id": "legal_vendor_contract_standards",
        "title": "Vendor Contract Standards",
        "department": "legal",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_LEGAL_FINANCE_EXEC,
        "last_updated": "2026-05-05",
        "format": "md",
        "body": """# Vendor Contract Standards

## Required Clauses
All vendor contracts must include data processing terms, a limitation of liability clause,
and a termination-for-convenience option with 30 days' notice.

## Insurance Requirements
Vendors handling customer data must carry cyber liability insurance of at least $2M per
occurrence.

## Renewal Review
Contracts above $100,000 annual value are reviewed by Legal and Finance jointly 60 days
before renewal.

## Exclusivity
Exclusivity clauses require General Counsel and CFO joint approval given their competitive
and financial impact.
""",
    },
    {
        "doc_id": "legal_whistleblower_policy",
        "title": "Whistleblower Policy",
        "department": "legal",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-01-10",
        "format": "md",
        "body": """# Whistleblower Policy

## Reporting Channels
Employees may report suspected legal or ethical violations through the anonymous ethics
hotline or directly to Legal or HR.

## Non-Retaliation
Retaliation against anyone who reports in good faith is strictly prohibited and is itself
grounds for disciplinary action.

## Investigation
Reports are investigated by Legal, with HR involved where the report concerns an employee
relations matter.

## Confidentiality
The identity of the reporter is kept confidential to the extent possible given the need to
investigate.
""",
    },
    # ---------------------------------------------------------------------- IT
    {
        "doc_id": "it_acceptable_use_policy",
        "title": "IT Acceptable Use Policy",
        "department": "it",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-01-10",
        "format": "md",
        "body": """# IT Acceptable Use Policy

## Company Devices
Company devices must run approved endpoint security software and receive security patches
within 7 days of release.

## Acceptable Use
Company systems may be used for incidental personal use but must not be used for illegal
activity, harassment, or running a personal business.

## Prohibited Software
Installing unlicensed or unapproved software on company devices is prohibited; request new
software through the IT service desk.

## Monitoring
The company monitors network traffic and device compliance for security purposes; employees
should have no expectation of privacy on company systems.
""",
    },
    {
        "doc_id": "it_password_security_policy",
        "title": "Password and Authentication Security Policy",
        "department": "it",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-02-28",
        "format": "md",
        "body": """# Password and Authentication Security Policy

## Password Requirements
Passwords must be at least 14 characters; the company uses a password manager and does not
enforce periodic rotation for compliant passwords.

## Multi-Factor Authentication
MFA is required for all systems containing customer data or financial information, with no
exceptions.

## Shared Accounts
Shared service accounts are prohibited except for break-glass emergency access, which is
logged and reviewed monthly.

## Credential Compromise
A suspected compromised credential must be reported to IT Security immediately; the affected
account is disabled pending investigation.
""",
    },
    {
        "doc_id": "it_data_classification_standard",
        "title": "Data Classification Standard",
        "department": "it",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-01-10",
        "format": "md",
        "body": """# Data Classification Standard

## Classification Levels
Data is classified as Public, Internal, Confidential, or Restricted. Restricted is the
default for any document whose owner has not explicitly classified it.

## Handling Requirements
| Level | Encryption at Rest | Sharing |
|---|---|---|
| Public | Not required | Unrestricted |
| Internal | Required | Employees only |
| Confidential | Required | Named roles only |
| Restricted | Required + access logging | Named roles only, logged |

## Labeling
Documents must be labeled with their classification in the metadata or header so downstream
systems, including search and retrieval tools, can enforce access control automatically.

## Default Rule
Any document without a declared classification must be treated as Restricted, never Public,
until an owner classifies it correctly.
""",
    },
    {
        "doc_id": "it_byod_policy",
        "title": "Bring Your Own Device Policy",
        "department": "it",
        "sensitivity": "internal",
        "allowed_roles": ROLES_ALL,
        "last_updated": "2026-03-11",
        "format": "md",
        "body": """# Bring Your Own Device Policy

## Eligibility
Personal phones may be enrolled in mobile device management to access email and chat, but
not internal engineering systems.

## Enrollment Requirements
Enrolled devices must have a passcode, remote wipe enabled, and current OS security updates.

## Data Separation
Company email and files on a personal device remain company property and can be remotely
wiped on termination without affecting personal data outside the managed container.

## Loss or Theft
A lost or stolen enrolled device must be reported to IT within 1 hour so it can be wiped
remotely.
""",
    },
    {
        "doc_id": "it_incident_management_procedure",
        "title": "IT Security Incident Management Procedure",
        "department": "it",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_IT_ENG_EXEC,
        "last_updated": "2026-06-05",
        "format": "md",
        "body": """# IT Security Incident Management Procedure

## Detection
Security alerts from monitoring tools are triaged by the on-call security analyst within
15 minutes.

## Containment
Compromised accounts are disabled and affected systems isolated from the network immediately
upon confirmation, before full investigation is complete.

## Notification
Confirmed incidents involving customer data trigger the Security Vulnerability Disclosure
Procedure and Legal notification within 4 hours.

## Evidence Preservation
Logs and forensic images related to a confirmed incident are preserved under a litigation
hold coordinated with Legal.
""",
    },
    {
        "doc_id": "it_access_provisioning_procedure",
        "title": "Access Provisioning and Deprovisioning Procedure",
        "department": "it",
        "sensitivity": "confidential",
        "allowed_roles": ROLES_IT_HR_EXEC,
        "last_updated": "2026-02-09",
        "format": "md",
        "body": """# Access Provisioning and Deprovisioning Procedure

## New Hire Provisioning
Standard system access is provisioned automatically based on department and role at the time
the HR system marks an employee as active, typically the morning of their start date.

## Role Changes
Access is reviewed and adjusted within 3 business days of a role change recorded in the HR
system; excess access from a prior role is removed, not just new access added.

## Offboarding
All system access is revoked within 1 hour of HR marking an employee as terminated,
regardless of time zone.

## Access Reviews
Quarterly access reviews require each manager to certify that their team's access remains
appropriate for their current role.
""",
    },
    {
        "doc_id": "it_disaster_recovery_plan",
        "title": "Disaster Recovery Plan",
        "department": "it",
        "sensitivity": "restricted",
        "allowed_roles": ROLES_IT_EXEC,
        "last_updated": "2026-04-25",
        "format": "md",
        "body": """# Disaster Recovery Plan

## Recovery Objectives
The company maintains a Recovery Time Objective (RTO) of 4 hours and a Recovery Point
Objective (RPO) of 15 minutes for all production systems.

## Failover Procedure
A regional outage triggers failover to the secondary region via the automated DR runbook,
executed by the on-call infrastructure lead.

## Testing
Full DR failover is tested twice a year; results and any gaps found are reported to the
executive team.

## Communication Plan
During an active DR event, the infrastructure lead is the single point of contact for status
updates to executive leadership until the incident is resolved.
""",
    },
]


def write_markdown(doc: dict, path: pathlib.Path) -> None:
    frontmatter = (
        "---\n"
        f"doc_id: {doc['doc_id']}\n"
        f"title: {doc['title']}\n"
        f"department: {doc['department']}\n"
        f"sensitivity: {doc['sensitivity']}\n"
        f"allowed_roles: {doc['allowed_roles']}\n"
        f"last_updated: {doc['last_updated']}\n"
        "---\n\n"
    )
    path.write_text(frontmatter + doc["body"], encoding="utf-8")


def write_docx(doc: dict, path: pathlib.Path) -> None:
    from docx import Document as DocxDocument

    d = DocxDocument()
    d.add_paragraph("---")
    d.add_paragraph(f"doc_id: {doc['doc_id']}")
    d.add_paragraph(f"title: {doc['title']}")
    d.add_paragraph(f"department: {doc['department']}")
    d.add_paragraph(f"sensitivity: {doc['sensitivity']}")
    d.add_paragraph(f"allowed_roles: {doc['allowed_roles']}")
    d.add_paragraph(f"last_updated: {doc['last_updated']}")
    d.add_paragraph("---")

    for line in doc["body"].split("\n"):
        stripped = line.strip()
        if stripped.startswith("### "):
            d.add_heading(stripped[4:], level=3)
        elif stripped.startswith("## "):
            d.add_heading(stripped[3:], level=2)
        elif stripped.startswith("# "):
            d.add_heading(stripped[2:], level=1)
        elif stripped.startswith("|"):
            d.add_paragraph(stripped)
        elif stripped:
            d.add_paragraph(stripped)
    d.save(str(path))


def write_pdf(doc: dict, path: pathlib.Path) -> None:
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos

    pdf = FPDF()
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)

    def line(text: str, size: int = 10, bold: bool = False) -> None:
        pdf.set_font("Helvetica", style="B" if bold else "", size=size)
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(
            w=pdf.epw, h=6, text=text, new_x=XPos.LMARGIN, new_y=YPos.NEXT
        )

    line("---")
    line(f"doc_id: {doc['doc_id']}")
    line(f"title: {doc['title']}")
    line(f"department: {doc['department']}")
    line(f"sensitivity: {doc['sensitivity']}")
    line(f"allowed_roles: {doc['allowed_roles']}")
    line(f"last_updated: {doc['last_updated']}")
    line("---")
    pdf.ln(2)

    for raw_line in doc["body"].split("\n"):
        stripped = raw_line.strip()
        # Keep the literal '#' markers in the PDF's text layer (styled
        # visually too) so a structure-aware loader can recover heading
        # levels from extracted PDF text, the same way it does for Markdown.
        if stripped.startswith("### "):
            line(stripped, size=12, bold=True)
        elif stripped.startswith("## "):
            line(stripped, size=13, bold=True)
        elif stripped.startswith("# "):
            line(stripped, size=15, bold=True)
        elif stripped:
            line(stripped)
    pdf.output(str(path))


DEPT_DIR = {
    "finance": "finance",
    "hr": "hr",
    "engineering": "engineering",
    "legal": "legal",
    "it": "it",
}


def main() -> None:
    for doc in DOCUMENTS:
        out_dir = DOCS_DIR / DEPT_DIR[doc["department"]]
        out_dir.mkdir(parents=True, exist_ok=True)
        fmt = doc["format"]
        if fmt == "md":
            write_markdown(doc, out_dir / f"{doc['doc_id']}.md")
        elif fmt == "docx":
            write_docx(doc, out_dir / f"{doc['doc_id']}.docx")
        elif fmt == "pdf":
            write_pdf(doc, out_dir / f"{doc['doc_id']}.pdf")
        else:
            raise ValueError(f"unknown format {fmt}")
    print(f"Generated {len(DOCUMENTS)} documents across {len(DEPT_DIR)} departments.")


if __name__ == "__main__":
    main()
