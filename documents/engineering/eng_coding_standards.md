---
doc_id: eng_coding_standards
title: Coding Standards
department: engineering
sensitivity: internal
allowed_roles: engineering, manager, exec, intern
last_updated: 2026-02-01
---

# Coding Standards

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
