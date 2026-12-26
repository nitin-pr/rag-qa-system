---
doc_id: eng_data_retention_policy
title: Engineering Data Retention Policy
department: engineering
sensitivity: confidential
allowed_roles: engineering, legal, it, exec
last_updated: 2026-05-30
---

# Engineering Data Retention Policy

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
