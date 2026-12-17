-- Industrii, nevoi, soluții: datele din Excel sunt întregi și nevoile din vizită
-- respectă drepturile vizitei.
\set ON_ERROR_STOP on
\pset pager off

\echo '--- 1. vocabularul e încărcat și legat corect ---'
do $$
begin
  if (select count(*) from public.solutions) <> 36 then
    raise exception 'Trebuie 36 de soluții, sunt %', (select count(*) from public.solutions);
  end if;
  if (select count(*) from public.industries) < 100 then
    raise exception 'Prea puține industrii: %', (select count(*) from public.industries);
  end if;
  if exists (select 1 from public.industries where cardinality(caen_main) = 0) then
    raise exception 'Fiecare industrie are nevoie de cel puțin un cod CAEN principal';
  end if;
  if exists (select 1 from public.industries i where not exists (
      select 1 from public.industry_needs n where n.industry_id = i.id)) then
    raise exception 'O industrie fără nicio nevoie nu are ce căuta în vizită';
  end if;
  if exists (select 1 from public.industry_needs where btrim(label) = '') then
    raise exception 'Nevoie fără text';
  end if;
  if exists (select 1 from public.industries where domain_id is not null
             and domain_id not in (select id from public.domains)) then
    raise exception 'Industrie legată de un domeniu inexistent';
  end if;
end $$;

\echo '--- 2. nevoile din vizită urmează drepturile vizitei ---'
insert into auth.users (id, email) values
  ('e0000000-0000-0000-0000-000000000001', 'owner@industrii.ro'),
  ('e0000000-0000-0000-0000-000000000002', 'agent1@industrii.ro'),
  ('e0000000-0000-0000-0000-000000000003', 'agent2@industrii.ro');

set role authenticated;
select set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-000000000001', false);

insert into public.organizations (name, join_domains)
values ('Romcrete Industrii', array['industrii.ro']);
insert into public.memberships (user_id, org_id, role)
select auth.uid(), id, 'owner' from public.organizations where name = 'Romcrete Industrii';
insert into public.memberships (user_id, org_id, role)
select u.id, o.id, 'agent'
from public.organizations o, (values
  ('e0000000-0000-0000-0000-000000000002'::uuid),
  ('e0000000-0000-0000-0000-000000000003'::uuid)) u(id)
where o.name = 'Romcrete Industrii';

insert into public.clients (org_id, owner_agent_id, name, industry_id)
select o.id, 'e0000000-0000-0000-0000-000000000002', 'Firmă cu industrie',
       (select id from public.industries order by position limit 1)
from public.organizations o where o.name = 'Romcrete Industrii';

insert into public.visits (org_id, client_id, agent_id)
select c.org_id, c.id, 'e0000000-0000-0000-0000-000000000002'
from public.clients c where c.name = 'Firmă cu industrie';

reset role;
set role authenticated;
select set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-000000000002', false);

do $$
declare
  v_visit uuid;
  v_need text;
begin
  select v.id into v_visit from public.visits v;
  select n.id into v_need from public.industry_needs n
  join public.clients c on c.industry_id = n.industry_id limit 1;
  if v_need is null then raise exception 'Industria firmei nu are nevoi'; end if;

  insert into public.visit_needs (visit_id, need_id, status) values (v_visit, v_need, 'da');
  -- „da” se corectează în „nu”, pe același rând.
  update public.visit_needs set status = 'nu' where visit_id = v_visit and need_id = v_need;
  if (select status from public.visit_needs where visit_id = v_visit and need_id = v_need) <> 'nu' then
    raise exception 'Corectura nu s-a salvat';
  end if;

  begin
    insert into public.visit_needs (visit_id, need_id, status)
    values (v_visit, v_need, 'poate');
    raise exception 'Un status inventat a fost acceptat';
  exception when check_violation then
    null;
  end;
end $$;

reset role;
-- Id-ul vizitei se citește ca superuser: agentul al doilea nu o vede.
select v.id as vizita, n.id as nevoia
from public.visits v, public.industry_needs n limit 1 \gset
select set_config('t.vizita', :'vizita', false), set_config('t.nevoia', :'nevoia', false);
set role authenticated;
select set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-000000000003', false);

do $$
begin
  if exists (select 1 from public.visit_needs) then
    raise exception 'Alt agent vede nevoile vizitei';
  end if;
  begin
    insert into public.visit_needs (visit_id, need_id, status)
    values (current_setting('t.vizita')::uuid, current_setting('t.nevoia'), 'da');
    raise exception 'Alt agent a scris pe vizita altcuiva';
  exception when insufficient_privilege then
    null;
  end;
end $$;

reset role;
set role authenticated;
select set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-000000000001', false);

do $$
begin
  if (select count(*) from public.visit_needs) <> 1 then
    raise exception 'Conducerea trebuie să vadă nevoile tuturor vizitelor';
  end if;
end $$;

reset role;
\echo '--- verificările pentru industrii și nevoi au trecut ---'
