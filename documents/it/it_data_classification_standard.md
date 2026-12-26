---
doc_id: it_data_classification_standard
title: Data Classification Standard
department: it
sensitivity: internal
allowed_roles: employee, manager, finance, hr, engineering, legal, it, exec, intern
last_updated: 2026-01-10
---

# Data Classification Standard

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
