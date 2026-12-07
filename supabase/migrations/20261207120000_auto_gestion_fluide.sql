insert into public.domains
  (id, label, short_label, unit, unit_label, unit_short, productivity_factor,
   pump_categories, tech_types, position)
values
  ('auto_fluide', 'Service auto — gestionarea fluidelor', 'Auto · fluide',
   'masina', 'mașini', 'mașini', 2.0,
   -- Rolurile Pulse au nume variabile, dar toate categoriile au acest prefix.
   '{"Pulse — *"}', null, 9);

update public.question_groups
set domains = array_append(domains, 'auto_fluide')
where id = 'alimentare'
  and not (domains @> array['auto_fluide']);
