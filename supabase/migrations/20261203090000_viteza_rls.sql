-- Viteza: drepturile de acces se verificau din nou la fiecare rând.
--
-- 1. Politicile chemau is_member(org_id) și is_org_admin(org_id) pentru fiecare
--    rând citit. Acum lista organizațiilor mele se calculează o dată pe
--    interogare, în (select ...), și rândurile se compară cu ea.
-- 2. can_see_client chema încă două funcții la fiecare apel, iar vederea
--    client_state îl cheamă de două ori pe firmă.
--
-- Cine ce vede și ce poate modifica rămâne neschimbat. Scriptul se
-- poate rula de mai multe ori fără erori.

-- ------------------------------------------------ organizațiile mele

create or replace function public.my_org_ids()
returns uuid[]
language sql
stable
security definer
set search_path = public
as $$
  select coalesce(array_agg(m.org_id), '{}')
  from public.memberships m
  where m.user_id = auth.uid();
$$;

create or replace function public.my_admin_org_ids()
returns uuid[]
language sql
stable
security definer
set search_path = public
as $$
  select coalesce(array_agg(m.org_id), '{}')
  from public.memberships m
  where m.user_id = auth.uid() and m.role in ('owner', 'admin');
$$;

-- ------------------------------------------------ accesul la o firmă, dintr-o citire

create or replace function public.can_see_client(p_client uuid)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1
    from public.clients c
    join public.memberships m on m.org_id = c.org_id and m.user_id = auth.uid()
    where c.id = p_client
      and (m.role in ('owner', 'admin') or c.owner_agent_id = auth.uid())
  );
$$;

-- ------------------------------------------------ politicile citite des

alter policy "clients: agentul pe ale lui, conducerea pe toate" on public.clients
  using (
    org_id = any ((select public.my_org_ids())::uuid[])
    and (org_id = any ((select public.my_admin_org_ids())::uuid[]) or owner_agent_id = (select auth.uid())))
  with check (
    org_id = any ((select public.my_org_ids())::uuid[])
    and (org_id = any ((select public.my_admin_org_ids())::uuid[]) or owner_agent_id = (select auth.uid())));

alter policy "vizite: agentul pe ale lui, conducerea pe toate" on public.visits
  using (org_id = any ((select public.my_org_ids())::uuid[]) and (
    org_id = any ((select public.my_admin_org_ids())::uuid[])
    or agent_id = (select auth.uid())
    or exists (select 1 from public.clients c where c.id = client_id and c.owner_agent_id = (select auth.uid()))))
  with check (org_id = any ((select public.my_org_ids())::uuid[]) and (
    org_id = any ((select public.my_admin_org_ids())::uuid[])
    or agent_id = (select auth.uid())
    or exists (select 1 from public.clients c where c.id = client_id and c.owner_agent_id = (select auth.uid()))));

alter policy "oferte: citire, urmează firma" on public.quotes
  using (org_id = any ((select public.my_org_ids())::uuid[]) and (
    org_id = any ((select public.my_admin_org_ids())::uuid[])
    or created_by = (select auth.uid())
    or exists (select 1 from public.clients c where c.id = client_id and c.owner_agent_id = (select auth.uid()))));

alter policy "oferte: creare, urmează firma" on public.quotes
  with check (org_id = any ((select public.my_org_ids())::uuid[]) and (
    org_id = any ((select public.my_admin_org_ids())::uuid[])
    or created_by = (select auth.uid())
    or exists (select 1 from public.clients c where c.id = client_id and c.owner_agent_id = (select auth.uid()))));

alter policy "oferte: modificare, urmează firma" on public.quotes
  using (org_id = any ((select public.my_org_ids())::uuid[]) and (
    org_id = any ((select public.my_admin_org_ids())::uuid[])
    or created_by = (select auth.uid())
    or exists (select 1 from public.clients c where c.id = client_id and c.owner_agent_id = (select auth.uid()))))
  with check (org_id = any ((select public.my_org_ids())::uuid[]) and (
    org_id = any ((select public.my_admin_org_ids())::uuid[])
    or created_by = (select auth.uid())
    or exists (select 1 from public.clients c where c.id = client_id and c.owner_agent_id = (select auth.uid()))));

alter policy "quote_items: acces prin ofertă" on public.quote_items
  using (exists (
    select 1 from public.quotes q
    where q.id = quote_id and q.org_id = any ((select public.my_org_ids())::uuid[])))
  with check (exists (
    select 1 from public.quotes q
    where q.id = quote_id and q.org_id = any ((select public.my_org_ids())::uuid[])));

alter policy "istoric: citire ca vizitele" on public.client_activities
  using (org_id = any ((select public.my_org_ids())::uuid[]) and (
    org_id = any ((select public.my_admin_org_ids())::uuid[])
    or agent_id = (select auth.uid())
    or exists (select 1 from public.clients c where c.id = client_id and c.owner_agent_id = (select auth.uid()))));

alter policy "catalog: toți membrii citesc" on public.catalog_items
  using (org_id = any ((select public.my_org_ids())::uuid[]));

alter policy "catalog: conducerea modifică" on public.catalog_items
  using      (org_id = any ((select public.my_admin_org_ids())::uuid[]))
  with check (org_id = any ((select public.my_admin_org_ids())::uuid[]));

alter policy "poze catalog: membrii citesc" on public.catalog_images
  using (org_id = any ((select public.my_org_ids())::uuid[]));

alter policy "poze catalog: conducerea modifică" on public.catalog_images
  using      (org_id = any ((select public.my_admin_org_ids())::uuid[]))
  with check (org_id = any ((select public.my_admin_org_ids())::uuid[]));

-- ------------------------------------------------ indecși

-- Istoricul pe perioadă (rapoarte, vizitele mele) și legătura cu oferta.
create index if not exists client_activities_org_date_idx
  on public.client_activities (org_id, occurred_at);
create index if not exists client_activities_quote_idx
  on public.client_activities (quote_id);
