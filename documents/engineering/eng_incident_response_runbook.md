---
doc_id: eng_incident_response_runbook
title: Incident Response Runbook
department: engineering
sensitivity: internal
allowed_roles: engineering, it, manager
last_updated: 2026-08-14
---

# Incident Response Runbook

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
