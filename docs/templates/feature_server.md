# Feature Spec: [FeatureName]

## Overview
[Single liner for this Feature]

## Data and Models

### Entities
- [Reference for project-wide used model]

## API Interface (Endpoints)

### 1. [Endpoint Name]
- Summary: [Summary]
- Method: [Method]
- Request(Input)
  - Header: [Header]
  - Body: [Body type]
- Response(Output)
  - [Cases with http status code and return type]

## Service Flow
- Step 1: [Receiving request and emitting response process step by step]

## Out of Scope
- [NOT-TO-IMPLEMENT for this feature]

## Units of Work
Whoever plans the work (the head, when roles are used) maintains this list. Each unit is one feature branch with its own `plan.md`; leave Branch empty until the unit is planned. Where a unit stands is read from git (`scripts/integrate --status`), not written here.

| Unit | Branch |
|---|---|
| [What the unit delivers] | `feature/[unit-of-work]` |
