---
doc_id: eng_architecture_overview
title: System Architecture Overview
department: engineering
sensitivity: internal
allowed_roles: engineering, manager, exec
last_updated: 2026-05-18
---

# System Architecture Overview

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
