---
doc_id: eng_api_design_guidelines
title: API Design Guidelines
department: engineering
sensitivity: internal
allowed_roles: engineering, manager, exec
last_updated: 2026-04-09
---

# API Design Guidelines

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
