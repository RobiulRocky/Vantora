create or replace function private.vantora_prevent_member_identity_change()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  if new.company_id is distinct from old.company_id
     or new.user_id is distinct from old.user_id then
    raise exception 'Workspace member identity is immutable; remove and re-invite the member';
  end if;
  return new;
end;
$$;

drop trigger if exists company_members_identity_immutable on public.company_members;
create trigger company_members_identity_immutable
before update on public.company_members
for each row execute function private.vantora_prevent_member_identity_change();
