-- Întrebările comune erau scrise pentru construcții și apăreau și la service-uri.

-- Cele două domenii auto trebuie să se deosebească din nume.
update public.domains set label = 'Vopsitorie auto (tinichigerie)', short_label = 'Vopsitorie auto'
where id = 'auto';

-- Alimentarea și șantierele nu au sens într-un atelier.
update public.question_groups
set domains = array_remove(array_remove(array_remove(domains, 'auto_fluide'), 'auto'), 'lemn')
where id = 'alimentare';

update public.question_options
set domains = '{constructii,industrial,izolatii,ignifugare,marcaje,injectari}'
where group_id = 'santier' and id in ('230v', 'trifazic', 'faracurent', 'distanta', 'acces');

update public.question_groups
set label_by_domain = label_by_domain || '{"auto":"Ce are în atelier?","lemn":"Ce are în atelier?"}'::jsonb
where id = 'santier';

-- Formulări potrivite service-ului.
update public.question_groups
set label_by_domain = label_by_domain || '{"auto_fluide":"Cât de interesat este de un sistem de gestionare a fluidelor?"}'::jsonb
where id = 'interes';

update public.question_groups
set label_by_domain = label_by_domain || '{"auto_fluide":"Ce echipamente ar avea nevoie?"}'::jsonb
where id = 'pompeCat';

update public.question_sections set title = 'Decizie și echipamente' where id = 'E';

update public.question_options as o
set label = w.label
from (values
  ('urmator',  'demo',      'Demonstrație / vede un exemplu'),
  ('obiectii', 'complicat', 'Pare prea complicat de folosit'),
  ('obiectii', 'aredeja',   'Folosește deja un echipament de la alt furnizor'),
  ('obiectii', 'maiieftin', 'A găsit ceva similar mai ieftin'),
  ('esc',      'compat',    'Compatibilitatea materialului sau fluidului cu echipamentul')
) as w(group_id, id, label)
where o.group_id = w.group_id and o.id = w.id;

-- Cine e de față într-un service.
update public.question_options
set domains = '{constructii,industrial,ignifugare,izolatii,marcaje,lemn,auto,injectari}'
where group_id = 'prezenti' and id in ('mester', 'muncitor', 'ing', 'client');

insert into public.question_options (group_id, id, label, position, domains) values
  ('prezenti', 'recep',   'Șef de service / recepție', 8, '{auto_fluide}'),
  ('prezenti', 'mecanic', 'Mecanic',                   9, '{auto_fluide}');
