---
doc_id: it_disaster_recovery_plan
title: Disaster Recovery Plan
department: it
sensitivity: restricted
allowed_roles: it, exec
last_updated: 2026-04-25
---

# Disaster Recovery Plan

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
