-- FMCG360 billing and audit tables. Prices are hypotheses; validate commercially before use.
create table if not exists public.plans (
 id text primary key, name text not null, monthly_price_bdt numeric(12,2) not null check(monthly_price_bdt>=0),
 user_limit integer not null check(user_limit>0), active boolean not null default true
);
insert into public.plans(id,name,monthly_price_bdt,user_limit) values
 ('starter','Starter',1499,3),('professional','Professional',4999,15)
on conflict(id) do nothing;
create table if not exists public.subscriptions (
 id uuid primary key default gen_random_uuid(), company_id uuid not null references public.companies(id) on delete cascade,
 plan_id text not null references public.plans(id), status text not null check(status in ('trialing','active','past_due','grace_period','suspended','cancelled','expired')),
 started_at timestamptz not null default now(), current_period_end timestamptz, created_at timestamptz not null default now()
);
create unique index if not exists one_current_subscription_per_company on public.subscriptions(company_id) where status in ('trialing','active','past_due','grace_period');
create table if not exists public.payments (
 id uuid primary key default gen_random_uuid(), company_id uuid not null references public.companies(id) on delete cascade,
 subscription_id uuid references public.subscriptions(id), amount_bdt numeric(12,2) not null check(amount_bdt>0),
 method text not null check(method in ('bank_transfer','bkash_merchant','nagad_merchant','other')),
 reference text not null, status text not null default 'pending' check(status in ('pending','verified','rejected')),
 submitted_by uuid not null, reviewed_by uuid, reviewed_at timestamptz, created_at timestamptz not null default now()
);
create table if not exists public.audit_logs (
 id bigserial primary key, company_id uuid references public.companies(id) on delete set null,
 actor_user_id uuid not null, action text not null, target_type text, target_id text, details jsonb not null default '{}'::jsonb,
 created_at timestamptz not null default now()
);
alter table public.plans enable row level security;
alter table public.subscriptions enable row level security;
alter table public.payments enable row level security;
alter table public.audit_logs enable row level security;
drop policy if exists plans_read_active on public.plans;
create policy plans_read_active on public.plans for select using(active);
drop policy if exists subscriptions_member_read on public.subscriptions;
create policy subscriptions_member_read on public.subscriptions for select using(public.fmcg360_is_member(company_id));
drop policy if exists payments_member_read on public.payments;
create policy payments_member_read on public.payments for select using(public.fmcg360_is_member(company_id));
drop policy if exists payments_admin_submit on public.payments;
create policy payments_admin_submit on public.payments for insert with check(public.fmcg360_is_admin(company_id) and submitted_by=public.fmcg360_user_id());
drop policy if exists payments_admin_review on public.payments;
create policy payments_admin_review on public.payments for update using(public.fmcg360_is_admin(company_id)) with check(public.fmcg360_is_admin(company_id));
drop policy if exists audit_admin_read on public.audit_logs;
create policy audit_admin_read on public.audit_logs for select using(company_id is not null and public.fmcg360_is_admin(company_id));
drop policy if exists audit_member_insert on public.audit_logs;
create policy audit_member_insert on public.audit_logs for insert with check(actor_user_id=public.fmcg360_user_id() and (company_id is null or public.fmcg360_is_member(company_id)));
revoke all on public.plans,public.subscriptions,public.payments,public.audit_logs from anon,authenticated;
-- Grant access to the dedicated backend database role only after reviewing deployment privileges.