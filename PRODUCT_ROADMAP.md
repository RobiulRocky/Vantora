# FMCG360 Product Roadmap

## Product scope
Bangladesh-first commercial intelligence platform for FMCG brands, distributors and agencies. The initial product is Brand Intelligence; other modules are phased.

## MVP — Brand Intelligence
- Sales overview: revenue, units, gross profit, gross margin.
- Trend analysis by date, product, category, brand and territory.
- Target versus achievement.
- CSV/XLSX ingestion with column mapping, validation preview, duplicate prevention, failed-row report and import history.
- Downloadable reports.

## Planned modules
1. Brand Intelligence
2. Retail Execution
3. Distribution Management
4. Marketing Intelligence
5. Sales Performance
6. Inventory Intelligence

## Tenant roles
Platform: Super Admin, Billing Admin, Support Admin.
Company: Owner, Admin, Manager, Analyst, Sales Executive, Viewer.

## Core data entities
companies, users, company_members, brands, products, sales_records, sales_targets, import_jobs, subscriptions, plans, payments, module_access, audit_logs.

## Security requirements (release blockers)
- Every tenant-owned row carries a non-null company_id.
- Enforce PostgreSQL row-level security and server-side authorization.
- Derive company scope from verified membership; never trust client-supplied company_id.
- Private storage paths and signed, short-lived access URLs.
- Audit sensitive actions and exports.
- Validate imports, enforce size/type limits and prevent formula injection in exports.
- Never expose secrets in source control or client bundles.
- Automated cross-tenant access tests.
- Backups with tested restoration and documented retention/export policy.

## Subscription hypotheses — validate with pilot customers
- Trial: 14 days.
- Starter: ৳1,499/month, up to 3 users.
- Professional: ৳4,999/month, up to 15 users.
- Enterprise: custom.
These are hypotheses, not confirmed market prices. Payment state must be verified server-side or reconciled by an authorized billing administrator. Never treat a browser redirect as proof of payment.

## Release gates
- Company A cannot read, update, export or infer Company B data.
- Import errors are visible and downloadable.
- Dashboard totals reconcile to imported source rows.
- Expired subscriptions do not silently delete customer data.
- Access changes and billing events are audited.
- Backup restore is demonstrated before production launch.
