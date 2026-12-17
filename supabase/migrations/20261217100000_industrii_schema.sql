-- Industrii, nevoi și soluții Graco, din Excelul „Baza clienți Romcrete după CAEN”.
--
-- Domeniile (9) hotărăsc unitatea de măsură și pompele sugerate; sunt prea late
-- ca să spună ce întrebi un brutar sau o fabrică de mobilă. Industria e treapta
-- mai fină: fiecare industrie vine cu nevoile ei tipice („Vrem să…”), iar fiecare
-- nevoie duce la o soluție Graco, cu mențiunea dacă Romcrete o vinde.
--
-- Vocabularul e comun tuturor organizațiilor, ca `domains`: îl citește oricine e
-- autentificat și se schimbă prin migrații. Datele vin în migrarea următoare.

-- --------------------------------------------------------------- soluțiile

create table public.solutions (
  id             text primary key,            -- S01 … S36, codurile din catalogul Graco
  label          text not null,
  what_it_does   text,
  example_models text,
  -- Cât din soluție vinde Romcrete: da / partial / nu. „Nu” înseamnă cerere
  -- neacoperită, nu ofertă.
  availability   text not null check (availability in ('da', 'partial', 'nu')),
  benefit        text,
  source_url     text,
  position       integer not null
);

-- ----------------------------------------------------------------- industrii

create table public.industries (
  id             text primary key,            -- slug: „firme_de_zugraveli_si_finisaje”
  label          text not null,
  -- Domeniul existent care i se potrivește; null acolo unde niciun domeniu nu se
  -- potrivește încă (transfer de fluide, dozare, lubrifiere industrială).
  domain_id      text references public.domains (id),
  -- Coduri CAEN Rev.3: baza pentru încadrarea automată a firmelor importate.
  caen_main      text[] not null default '{}',
  caen_secondary text[] not null default '{}',
  position       integer not null
);

create index industries_domain_idx on public.industries (domain_id);
create index industries_caen_main_idx on public.industries using gin (caen_main);

-- -------------------------------------------------------------------- nevoi

create table public.industry_needs (
  id          text primary key,               -- N001 …
  industry_id text not null references public.industries (id) on delete cascade,
  -- Continuarea lui „Vrem să…”, așa cum o spune clientul.
  label       text not null,
  fluid       text,
  solution_id text not null references public.solutions (id),
  source_url  text,
  note        text,
  position    integer not null
);

create index industry_needs_industry_idx on public.industry_needs (industry_id, position);
create index industry_needs_solution_idx on public.industry_needs (solution_id);

alter table public.solutions      enable row level security;
alter table public.industries     enable row level security;
alter table public.industry_needs enable row level security;

create policy "soluții: citire"  on public.solutions      for select to authenticated using (true);
create policy "industrii: citire" on public.industries     for select to authenticated using (true);
create policy "nevoi: citire"    on public.industry_needs for select to authenticated using (true);

-- ------------------------------------------------- industria unei firme

alter table public.clients
  add column industry_id text references public.industries (id) on delete set null;

create index clients_industry_idx on public.clients (org_id, industry_id);

comment on column public.clients.industry_id is
  'Industria firmei, din vocabularul comun. Hotărăște nevoile tipice din vizită. Independentă de `domain`.';

-- ------------------------------------------------- nevoile dintr-o vizită

-- Un rând pe nevoie și pe vizită: agentul a confirmat-o („da”) sau a infirmat-o
-- („nu”). O nevoie fără rând nu s-a discutat. Stau într-un tabel propriu, nu în
-- `visits.answers`, ca „nu” dintr-o vizită să poată corecta „da” dintr-una
-- veche, iar rapoartele să poată număra pe industrie și soluție.
create table public.visit_needs (
  visit_id   uuid not null references public.visits (id) on delete cascade,
  need_id    text not null references public.industry_needs (id) on delete cascade,
  status     text not null check (status in ('da', 'nu')),
  updated_at timestamptz not null default now(),
  primary key (visit_id, need_id)
);

create index visit_needs_need_idx on public.visit_needs (need_id, status);

alter table public.visit_needs enable row level security;

-- Politica vizitelor se aplică și în subinterogare: cine nu vede vizita, nu
-- vede nici nevoile ei.
create policy "nevoi vizită: prin vizită" on public.visit_needs
  for all to authenticated
  using (exists (select 1 from public.visits v where v.id = visit_id))
  with check (exists (select 1 from public.visits v where v.id = visit_id));
