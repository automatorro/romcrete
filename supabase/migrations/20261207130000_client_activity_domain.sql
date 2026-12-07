alter table public.clients
  add column activity_domain text
    check (activity_domain is null or length(btrim(activity_domain)) between 2 and 120);

comment on column public.clients.activity_domain is
  'Descrierea liberă a activității sau specializării firmei, completată de utilizator.';
