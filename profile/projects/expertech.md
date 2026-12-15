---
slug: expertech
title: EXPERTECH FM - operations platform for a facility-management company
status: Private project, in development
stack: [Python, FastAPI, PostgreSQL + pgvector, React, TypeScript, Docker, Groq / Gemini]
---
## The idea
Facility-management companies run on contracts, technicians and recurring visits, and most of that is tracked in spreadsheets and chat groups. EXPERTECH is an internal web platform that turns those operations into one system: it plans the month's preventive maintenance automatically, tracks every fault and extra visit against the contract, records what is spent and what is invoiced, and shows management where the money and the work stand.

## What the system does
- **Preventive-maintenance scheduling:** generates each site's monthly visits inside the contract window, assigns technicians by trade, never double-books anyone, falls back to a supervisor when a trade has no specialist, and runs by itself before the month starts.
- **Work orders:** faults and extra visits from creation to close, counted against the number of visits each contract includes, with a warning when a visit should be billed separately.
- **Finance:** expenses with category, site and receipt; monthly invoices with VAT; payment tracking; profit and loss per site, with shared costs such as payroll spread across sites by the days technicians actually worked.
- **Management dashboard:** revenue, cost, profit and margin, trends, receivables, open and overdue work, preventive-maintenance compliance, and technician utilisation.

## Where AI comes in (planned)
The next phase adds an AI agent on top of the operational data: retrieval-augmented generation over a PostgreSQL + pgvector store so managers can ask questions about sites, contracts and costs in natural language and get answers grounded in the system's own records. A multi-provider model layer (Groq first, Google Gemini as fallback) is already in place; the retrieval and agent parts are not built yet.

## Why it matters to my profile
It is a real business problem with real constraints (scheduling rules, money, contracts), built as a full-stack, containerised, tested application. It is in development and not deployed to production. The RAG and agent layer is planned, not built yet; I am preparing to apply those skills to this operational data.

## Notes
The code is kept in a private repository because it contains client-specific commercial data. This page describes the idea and the architecture only; no client names or contract figures are included.
