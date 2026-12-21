---
slug: expertech
title: EXPERTECH FM - operations platform for a facility-management company
status: Private project, built and tested, not yet deployed
stack: [Python, FastAPI, PostgreSQL + pgvector, React, TypeScript, PWA, Docker, Caddy, Playwright, Groq / Gemini]
---
## The idea
Facility-management companies run on contracts, technicians and recurring visits, and most of that is tracked in spreadsheets and chat groups. EXPERTECH is an internal web platform that turns those operations into one system: it plans the month's preventive maintenance automatically, tracks every fault and extra visit against the contract, records what is spent and what is invoiced, and shows management where the money and the work stand.

## What the system does
- **Preventive-maintenance scheduling:** generates each site's monthly visits inside the contract window, assigns technicians by trade, never double-books anyone, falls back to a supervisor when a trade has no specialist, and runs by itself before the month starts.
- **Work orders:** faults and extra visits from creation to close, counted against the number of visits each contract includes, with a warning when a visit should be billed separately.
- **Finance:** expenses with category, site and receipt; monthly invoices with VAT; payment tracking; profit and loss per site, with shared costs such as payroll spread across sites by the days technicians actually worked.
- **Management dashboard:** revenue, cost, profit and margin, trends, receivables, open and overdue work, preventive-maintenance compliance, and technician utilisation.
- **Staff sign-up with human review:** a new employee uploads both sides of a national ID; Gemini Vision reads it, the person confirms the data, and the system checks it (name match, a valid ID number, no duplicates). An admin or HR reviews the request and picks the role. Roles and permissions are editable, and technicians see only their own work.
- **Audit and monitoring:** an audit log of changes and logins, in-app notifications, and a system-monitor page.
- **Mobile use:** a progressive web app so technicians can use it from a phone.

## Where AI comes in (built)
- **Assistant with tools:** a chat in Arabic that answers from live data through read-only tools (dashboard, work orders, schedule, finance, invoices, team), each limited to what the signed-in user may see. Groq is the primary model and Google Gemini the fallback.
- **Document RAG:** uploaded documents are chunked, embedded with Gemini and stored in PostgreSQL + pgvector; answers cite the file and page.
- **Monthly reports:** one report per site per month with an AI-written summary, generated automatically on the 1st.
- **ID reading:** structured extraction from ID photos, always followed by human confirmation.
The AI layer is covered by automated tests with the model calls mocked. It has not run against real production usage.

## Why it matters to my profile
It is a real business problem with real constraints (scheduling rules, money, contracts, permissions), built end to end as a full-stack, containerised application with about 76 backend tests and a Playwright end-to-end suite, plus deployment scripts (HTTPS reverse proxy, backups, restore). It is ready to deploy but currently runs locally; it is not live for real users yet, so I do not claim production experience from it.

## Notes
The code is kept in a private repository because it contains client-specific commercial data. This page describes the idea and the architecture only; no client names or contract figures are included.
