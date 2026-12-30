# Vantora — MVP Preview

Vantora is a planned multi-tenant B2B SaaS product for FMCG brands, distributors and sales/marketing teams. This repository contains the Vantora project only.

## Project contents
- Browser-based dashboard preview (`index.html`)
- FastAPI backend foundation (`backend/`)
- PostgreSQL schema and migrations (`database/`)
- Deployment and production-readiness documentation

## Current status
This is an in-progress project, not a production-ready SaaS application. The browser dashboard is a prototype; authentication, tenant isolation, backend deployment and operational controls still require completion and verification.

## Preview
Open `index.html` in a modern browser. It uses synthetic demonstration data.

## Security
Do not commit credentials, API keys, database passwords or real customer data. Use environment variables and the deployment provider's secret manager.