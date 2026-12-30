# FMCG360 API foundation

Python 3.11+ required.

1. Create and activate a virtual environment.
2. Install: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set database/JWKS/issuer values.
4. Apply `../database/001_initial_schema.sql` with a trusted migration connection.
5. Run from this directory: `uvicorn app.main:app --reload`.

Protected endpoints require `Authorization: Bearer <Supabase access token>`. JWT signature, issuer, audience and expiry are checked against the configured JWKS. User identity is derived from the verified token and applied as transaction-local database context.

Endpoints: `GET /health`, `GET /api/v1/workspaces`, `POST /api/v1/workspaces`, and `GET /api/v1/dashboard/summary?company_id=...`.

This is a foundation scaffold, not production-ready deployment. Configure a dedicated backend DB role, TLS, secret management, rate limits, audit logging, migration permissions, and cross-tenant integration tests before real customer data. Secure CSV import is not implemented yet.

## Additional endpoints
- `POST /api/v1/sales/import?company_id=...` — CSV upload (8 MB cap, UTF-8, required-column validation, all-or-nothing validation, deterministic duplicate keys). Only owners/admins can import.
- `GET /api/v1/workspaces/{company_id}/members` — list workspace members.
- `POST /api/v1/workspaces/{company_id}/members` — add an existing authenticated user by user UUID; owner/admin only. This is not an email invitation workflow yet.
- `GET /api/v1/plans` — list active plan catalogue.
- `GET /api/v1/workspaces/{company_id}/subscription` — read subscription.
- `POST /api/v1/workspaces/{company_id}/payments` — submit a pending manual payment record. No payment gateway is connected and no subscription is activated automatically.

## Database migrations
Apply `../database/001_initial_schema.sql` followed by `../database/002_billing_audit.sql` using a privileged migration connection. Configure least-privilege grants for the API database role separately. Keep migration credentials separate from runtime credentials.

## CI
GitHub Actions runs Python bytecode compilation and the health endpoint test on relevant pushes and pull requests.

## Remaining before production
- Provision Supabase project, configure allowed redirect URLs and JWT issuer/JWKS values.
- Set up a dedicated least-privilege runtime database role and validate RLS behaviour using two test tenants.
- Add email invitations, robust CSV dialect handling, import job persistence and downloadable error reports.
- Add payment-provider integration or a controlled finance-admin reconciliation workflow; do not treat a client callback as payment proof.
- Add rate limiting, request logging, monitoring, backups/restore drills, security review and deployment secrets.
- Build a real authenticated web frontend and connect it to these API endpoints.