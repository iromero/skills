# Threat Model: <feature or component>

**Date**: <date>
**Owner**: <name>
**Scope**: <what is in this model; link to design or code>

## System overview

<Short description, data flows and trust boundaries. Optional diagram.>

## Assets

| Asset | Why it matters | Where it lives |
|---|---|---|
| | | |

## Threat actors

| Actor | Capabilities | In scope? |
|---|---|---|
| <external attacker> | | |
| <compromised dependency> | | |
| <malicious or phished user> | | |
| <insider / privileged operator> | | |

## STRIDE analysis

Repeat this table per component, endpoint or data flow. Write "N/A" with a reason where a category does not apply.

### <Component / flow name>

| Category | Threat | Mitigation | Status (planned / done / accepted) |
|---|---|---|---|
| **S**poofing | | | |
| **T**ampering | | | |
| **R**epudiation | | | |
| **I**nformation disclosure | | | |
| **D**enial of service | | | |
| **E**levation of privilege | | | |

## Supply-chain dependencies

| Dependency | Used by | Version pinning | Update mechanism | Risk |
|---|---|---|---|---|
| | | | | |

## Invariants

Properties that must keep holding. Every future change is checked against them.

1. <e.g. no wildcard actions or resources in access policies>
2. <e.g. every state-changing decision is written to an append-only audit log>

## Out of scope / deferred

- <item and reason>

## Follow-ups

| Action | Owner | Ticket |
|---|---|---|
| | | |
