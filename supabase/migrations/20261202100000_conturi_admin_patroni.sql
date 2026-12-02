-- Patronii firmei au acces de administrator.
--
-- mircea@romcrete.ro și rlupan@romcrete.ro trebuie să vadă și să modifice tot,
-- ca administratorul. Înscrierea pe domeniu îi punea ca agenți, iar în aplicație
-- nu există un ecran de roluri, așa că două lucruri:
--   1. cei care și-au făcut deja cont sunt promovați acum;
--   2. cei care nu și-au făcut încă (sau își refac contul) intră direct ca admin.

-- 1. Conturile existente.
update public.memberships m
set role = 'admin'
from auth.users u
where u.id = m.user_id
  and lower(u.email) in ('mircea@romcrete.ro', 'rlupan@romcrete.ro')
  and m.role = 'agent';

-- 2. Conturile viitoare: aceeași funcție ca înainte, cu rolul ales după email.
create or replace function public.join_org_by_domain()
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  v_email   text;
  v_domain  text;
  v_org     uuid;
  v_matches int;
  v_role    public.member_role;
begin
  if auth.uid() is null then
    raise exception 'Trebuie să fii autentificat.';
  end if;

  if exists (select 1 from public.memberships where user_id = auth.uid()) then
    return (select org_id from public.memberships where user_id = auth.uid() limit 1);
  end if;

  select lower(email) into v_email from auth.users where id = auth.uid();
  if v_email is null then return null; end if;
  v_domain := split_part(v_email, '@', 2);

  select count(*), (array_agg(o.id))[1] into v_matches, v_org
  from public.organizations o
  where exists (
    select 1 from unnest(o.join_domains) d where lower(d) = v_domain
  );

  if v_matches <> 1 then return null; end if;

  v_role := case
    when v_email in ('mircea@romcrete.ro', 'rlupan@romcrete.ro') then 'admin'::public.member_role
    else 'agent'::public.member_role
  end;

  insert into public.memberships (user_id, org_id, role)
  values (auth.uid(), v_org, v_role)
  on conflict (user_id, org_id) do nothing;

  return v_org;
end;
$$;

comment on function public.join_org_by_domain() is
  'Înscrie utilizatorul curent în firma care revendică domeniul emailului: admin pentru patroni, agent pentru ceilalți. Null = nu are drept de intrare.';
