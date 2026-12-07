# Feature Spec: [FeatureName]

## Overview
[Single liner for this Feature]

## Data and Models

### Entities
- [Reference for project-wide used model]

### Local Types
- [Locally used models, can be found inside the feature]

## UI Structure

### 1. [First Screen]
- [Single liner for the Screen]
  - [Component 1 and description]
  - [Component 2, ...]

## Interaction Flow
- [First Scenario]
  - [How it Flows]
  - [Branches]

## Out of Scope
- [NOT-TO-IMPLEMENT for this feature]

## Units of Work
Whoever plans the work (the head, when roles are used) maintains this list. Number the units in the order to build them; After names the units that must be integrated first. Each unit is one feature branch with its own `plan.md`; leave Branch empty until the unit is planned. Where a unit stands is read from git (`scripts/integrate --status`), not written here.

| # | Unit | After | Branch |
|---|---|---|---|
| 1 | [What the unit delivers] | [Numbers of the units it needs, or none] | `feature/[unit-of-work]` |
