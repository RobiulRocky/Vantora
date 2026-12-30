# Vantora production deployment gate

This file records the minimum deployment sequence. Do not put real customer data into the demo until every gate is complete.

## Current state

- Supabase project exists in Singapore.
- Core tenant, sales, billing and audit tables are installed.
- RLS is enabled on all seven public tables.
- The runtime permission role `vantora_app` exists with no login.
- The Render static site is only a browser-based synthetic-data prototype. It is not an authenticated SaaS frontend.
- The FastAPI backend has not yet been deployed.
- No payment gateway, invitation workflow, persistent import job queue, or tenant-isolation integration suite is connected.

## 1. Create a dedicated database login

Do not use the Supabase `postgres`, `service_role`, or table-owner credentials in the API.

In Supabase SQL Editor, create a separate login role that inherits the grants from `vantora_app`. Replace the placeholder with a newly generated strong password and store it only in your password manager and Render secret settings:

```sql
create role vantora_runtime
  login
  password '<GENERATE_A_LONG_RANDOM_PASSWORD>'
  in role vantora_app;
```

The role must remain non-superuser and must not have `BYPASSRLS`. Do not paste the password into GitHub, source code, or chat.

In Supabase Dashboard → Project Settings → Database, copy the Session pooler connection string for this runtime login. Use TLS (`sslmode=require` or stronger). Confirm the username is the runtime login expected by the pooler.

## 2. Configure Render secrets

Create the Vantora API web service from this repository:

- Runtime: Python
- Region: Singapore
- Root directory: `fmcg360/backend`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Liveness check: `/health`
- Readiness check: `/ready`

Set these values in Render's Environment tab. Never commit real values:

- `DATABASE_URL`: session-pooler URL for `vantora_runtime`, with TLS.
- `SUPABASE_JWKS_URL`: `https://axhytdisiohagodkdxzv.supabase.co/auth/v1/.well-known/jwks.json`
- `SUPABASE_ISSUER`: `https://axhytdisiohagodkdxzv.supabase.co/auth/v1`
- `SUPABASE_AUDIENCE`: `authenticated`
- `CORS_ORIGINS`: exact HTTPS origin(s) of the real Vantora frontend, comma-separated. Do not use `*`.
- `ENVIRONMENT`: `production`

Deploy only after all required values are present. Confirm both `/health` and `/ready` return success.

## 3. Authentication and frontend

The current static page is a preview only. Before customer onboarding:

- Build the actual Next.js/TypeScript frontend.
- Use Supabase Auth with verified email and secure session handling.
- Set production Site URL and exact redirect allow-list in Supabase Auth settings.
- Do not expose database credentials, secret keys, or service-role keys in browser variables.
- Connect frontend calls to the FastAPI API; do not let the browser write tenant tables directly.
- Implement invite/accept flows and account recovery before opening registration.
- Add role-aware UI, but keep all authorization checks on the API/database side.

## 4. Required security and reliability tests

Before accepting real customer data, verify:

- A user from Company A cannot read, insert, update, or delete Company B records.
- Workspace creation creates exactly one owner membership.
- Admins cannot promote themselves or others to owner/admin.
- CSV upload rejects malformed, oversized, non-finite and duplicate rows safely.
- Payment submission cannot activate a subscription; only a trusted reconciliation process may do that.
- Rate limits, request-size limits, secure headers, structured redacted logs and alerting are configured.
- Supabase backups/PITR match the business recovery objective and a restore drill has passed.
- A security review and dependency vulnerability scan have passed.

## 5. Billing and operations

Payment plans currently in the database are provisional. Do not charge customers until prices, tax treatment, terms, refund rules and payment reconciliation are validated. Add provider webhook signature verification or a restricted finance-admin reconciliation workflow before changing payment status or subscription entitlements.

Set up uptime monitoring, error reporting, database alerts, backup checks, incident contacts and a documented rollback process.

## Go-live decision

Vantora is not production-ready until the backend is deployed with the dedicated runtime role, a real authenticated frontend is connected, tenant-isolation tests pass, and backup/restore plus operational checks are complete.
