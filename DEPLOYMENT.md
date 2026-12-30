# FMCG360 Deployment Checklist

## Static preview
The repository includes `.github/workflows/fmcg360-pages.yml`. It publishes the `fmcg360/` folder to GitHub Pages. The first deployment is initiated automatically after changes to the preview. Check the Actions tab for the run and its published URL. If GitHub Pages is disabled for the repository, enable it with GitHub Actions as the build/deployment source in Settings → Pages.

## API hosting
A Render Blueprint is provided at `fmcg360/render.yaml`. Connect this repository to Render and create the `fmcg360-api` service from the blueprint. Set these environment variables in the Render service dashboard:
- `DATABASE_URL`: TLS PostgreSQL connection string for a dedicated least-privilege API database role.
- `SUPABASE_JWKS_URL`: `https://PROJECT_REF.supabase.co/auth/v1/.well-known/jwks.json`.
- `SUPABASE_ISSUER`: `https://PROJECT_REF.supabase.co/auth/v1`.
- `CORS_ORIGINS`: exact deployed frontend origin(s), comma-separated.

## Supabase setup
1. Create a Supabase project and enable the authentication providers you intend to support.
2. Apply `database/001_initial_schema.sql` then `database/002_billing_audit.sql` using the SQL editor or a trusted migration connection.
3. Create a dedicated non-owner runtime database role. Grant only the required table/function privileges to it. The runtime role must not bypass row-level security and must not be a superuser, table owner, or service role with RLS bypass.
4. Test with two separate users and two workspaces. Confirm that cross-workspace reads and writes fail.
5. Configure redirect URLs and email settings before enabling email invitations.

## Secrets
Never put Supabase service-role keys, database passwords, payment secrets, or JWT signing secrets in Git. Add secrets only in the hosting provider's encrypted environment-variable settings.

## Current release boundary
The static dashboard is a preview and does not yet call the API. The API supports workspace creation/listing, sales summary, CSV import, member records, plan listing, subscription lookup, and pending manual payment submission. There is no live Supabase project, payment gateway, email invitation provider, or production database connected from this repository. Do not use it with real customer data until the tenant isolation tests, database grants, security review, backups, monitoring and deployment checks have passed.