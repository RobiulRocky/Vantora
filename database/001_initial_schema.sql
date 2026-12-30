-- FMCG360 initial PostgreSQL schema. Apply through a trusted migration process.
create extension if not exists pgcrypto;

create table if not exists public.companies (
 id uuid primary key default gen_random_uuid(),
 name text not null check(char_length(trim(name)) between 2 and 160),
 country_code char(2) not null default 'BD',
 owner_user_id uuid not null,
 created_at timestamptz not null default now()
);
create table if not exists public.company_members (
 company_id uuid not null references public.companies(id) on delete cascade,
 user_id uuid not null,
 role text not null check(role in ('owner','admin','manager','analyst','sales_executive','viewer')),
 created_at timestamptz not null default now(),
 primary key(company_id,user_id)
);
create table if not exists public.sales_records (
 id uuid primary key default gen_random_uuid(),
 company_id uuid not null references public.companies(id) on delete cascade,
 source_key text,
 sale_date date not null,
 region text not null,
 category text not null,
 product_name text not null,
 units numeric(16,2) not null check(units>=0),
 revenue numeric(16,2) not null check(revenue>=0),
 gross_profit numeric(16,2) not null,
 created_at timestamptz not null default now(),
 unique(company_id,source_key)
);
create index if not exists sales_company_date_idx on public.sales_records(company_id,sale_date);

-- The API sets this transaction-local identity only after validating the Supabase JWT.
create or replace function public.fmcg360_user_id() returns uuid language sql stable as $$
 select nullif(current_setting('app.user_id',true),'')::uuid
$$;
create or replace function public.fmcg360_is_member(target uuid) returns boolean
language sql stable security definer set search_path=public as $$
 select exists(select 1 from public.company_members m where m.company_id=target and m.user_id=public.fmcg360_user_id())
$$;
create or replace function public.fmcg360_is_admin(target uuid) returns boolean
language sql stable security definer set search_path=public as $
 select exists(select 1 from public.company_members m where m.company_id=target and m.user_id=public.fmcg360_user_id() and m.role in ('owner','admin'))
$;
create or replace function public.fmcg360_can_claim_owner(target uuid) returns boolean
language sql stable security definer set search_path=public as $
 select exists(select 1 from public.companies c where c.id=target and c.owner_user_id=public.fmcg360_user_id())
$;

alter table public.companies enable row level security;
alter table public.company_members enable row level security;
alter table public.sales_records enable row level security;
drop policy if exists companies_member_read on public.companies;
create policy companies_member_read on public.companies for select using(public.fmcg360_is_member(id));
drop policy if exists companies_owner_create on public.companies;
create policy companies_owner_create on public.companies for insert with check(owner_user_id=public.fmcg360_user_id());
drop policy if exists members_workspace_read on public.company_members;
create policy members_workspace_read on public.company_members for select using(public.fmcg360_is_member(company_id));
drop policy if exists members_owner_insert on public.company_members;
create policy members_owner_insert on public.company_members for insert with check(
 (user_id=public.fmcg360_user_id() and role='owner' and public.fmcg360_can_claim_owner(company_id))
 or public.fmcg360_is_admin(company_id)
);
drop policy if exists sales_member_read on public.sales_records;
create policy sales_member_read on public.sales_records for select using(public.fmcg360_is_member(company_id));
drop policy if exists sales_admin_write on public.sales_records;
create policy sales_admin_write on public.sales_records for all using(public.fmcg360_is_admin(company_id)) with check(public.fmcg360_is_admin(company_id));

-- Configure a dedicated backend database role and grants during deployment.
-- Do not grant browser roles access to these tables or expose DATABASE_URL to clients.
