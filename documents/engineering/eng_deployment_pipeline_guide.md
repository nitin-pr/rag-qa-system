---
doc_id: eng_deployment_pipeline_guide
title: Deployment Pipeline Guide
department: engineering
sensitivity: internal
allowed_roles: engineering, it, manager
last_updated: 2026-07-02
---

# Deployment Pipeline Guide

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
