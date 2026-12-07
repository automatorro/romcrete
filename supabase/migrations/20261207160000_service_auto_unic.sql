-- Un singur domeniu „Service auto”: întâi ce servicii are, apoi întrebările lor.
update public.domains set label = 'Service auto', short_label = 'Service auto' where id = 'auto_fluide';

-- Migrația nu are utilizator autentificat, deci protecția „doar conducerea
-- schimbă încadrarea” ar opri mutarea. Se suspendă numai cât durează.
alter table public.clients disable trigger clients_guard_classification;

-- O ocupație cu același nume în ambele domenii rămâne o singură dată.
update public.clients c
set occupation_id = nou.id
from public.org_occupations vechi
join public.org_occupations nou
  on nou.org_id = vechi.org_id and nou.domain_id = 'auto_fluide'
 and lower(btrim(nou.label)) = lower(btrim(vechi.label))
where vechi.domain_id = 'auto' and c.org_id = vechi.org_id and c.occupation_id = vechi.id;

delete from public.org_occupations vechi
using public.org_occupations nou
where vechi.domain_id = 'auto' and nou.domain_id = 'auto_fluide'
  and nou.org_id = vechi.org_id and lower(btrim(nou.label)) = lower(btrim(vechi.label));

update public.org_occupations set domain_id = 'auto_fluide' where domain_id = 'auto';
update public.clients set domain = 'auto_fluide' where domain = 'auto';
delete from public.domains where id = 'auto';

alter table public.clients enable trigger clients_guard_classification;

update public.question_sections set title = 'Service-ul' where id = 'FL';

update public.question_groups
set label_by_domain = label_by_domain || '{"auto_fluide":"Cât de interesat este de echipamente noi?"}'::jsonb
where id = 'interes';

insert into public.question_groups (id, section_id, label, kind, allows_note, position, domains) values
  ('fl_vehicule', 'FL', 'Ce vehicule servește?',                 'single', false,  1, '{auto_fluide}'),
  ('fl_servicii', 'FL', 'Ce servicii are?',                      'multi',  true,   3, '{auto_fluide}'),
  ('fl_tancuri',  'FL', 'Ulei: cum verifică nivelul în tancuri?', 'single', false, 14, '{auto_fluide}'),
  ('fl_uzat',     'FL', 'Ulei: cum strânge uleiul uzat?',         'single', false, 15, '{auto_fluide}'),
  ('gr_cum',      'FL', 'Gresare: cum gresează?',                 'single', true,  20, '{auto_fluide}'),
  ('gr_des',      'FL', 'Gresare: cât de des?',                   'single', false, 21, '{auto_fluide}'),
  ('ab_cum',      'FL', 'AdBlue: cum îl livrează?',               'single', true,  30, '{auto_fluide}'),
  ('ab_cant',     'FL', 'AdBlue: ce cantitate pe lună?',          'single', false, 31, '{auto_fluide}'),
  ('vp_pistoale', 'FL', 'Vopsitorie: ce pistoale folosește?',     'single', true,  40, '{auto_fluide}'),
  ('vp_cabina',   'FL', 'Vopsitorie: ce cabină are?',             'single', false, 41, '{auto_fluide}'),
  ('vp_masini',   'FL', 'Vopsitorie: câte mașini pe săptămână?',  'single', false, 42, '{auto_fluide}'),
  ('ac_cum',      'FL', 'Anticoroziv: cum aplică?',               'single', true,  50, '{auto_fluide}'),
  ('ac_des',      'FL', 'Anticoroziv: cât de des?',               'single', false, 51, '{auto_fluide}');

update public.question_groups as g
set position = w.position, label = w.label
from (values
  ('fl_posturi',    2, 'Câte posturi de lucru are?'),
  ('fl_schimburi', 10, 'Ulei: câte schimburi face pe zi?'),
  ('fl_livrare',   11, 'Ulei: cum ajunge la mașină?'),
  ('fl_evidenta',  12, 'Ulei: cum știe cât s-a consumat?'),
  ('fl_pierderi',  13, 'Ulei: se întâmplă să lipsească sau să rămână nefacturat?'),
  ('fl_lucrari',   90, 'Are în plan lucrări la atelier?')
) as w(id, position, label)
where g.id = w.id;

insert into public.question_options (group_id, id, label, position) values
  ('fl_vehicule', 'auto',     'Autoturisme și utilitare', 1),
  ('fl_vehicule', 'camioane', 'Camioane și autobuze',     2),
  ('fl_servicii', 'ulei',         'Revizii și schimb de ulei',         1),
  ('fl_servicii', 'mecanica',     'Mecanică și gresare',               2),
  ('fl_servicii', 'adblue',       'AdBlue',                            3),
  ('fl_servicii', 'vopsitorie',   'Vopsitorie',                        4),
  ('fl_servicii', 'anticoroziv',  'Anticoroziv / antifonare șasiu',    5),
  ('fl_servicii', 'tinichigerie', 'Tinichigerie',                      6),
  ('fl_servicii', 'detailing',    'Spălătorie și detailing',           7),
  ('fl_servicii', 'vulcanizare',  'Vulcanizare și geometrie',          8),
  ('fl_servicii', 'clima',        'Climă (freon)',                     9),
  ('fl_servicii', 'parbrize',     'Parbrize',                         10),
  ('fl_servicii', 'electrica',    'Electrică și diagnoză',            11),
  ('fl_servicii', 'itp',          'ITP',                              12),
  ('fl_servicii', 'tahograf',     'Tahograf',                         13),
  ('fl_tancuri', 'fara',    'N-are tancuri',        1),
  ('fl_tancuri', 'ochi',    'Cu ochiul sau cu tija', 2),
  ('fl_tancuri', 'senzori', 'Are senzori',          3),
  ('fl_uzat', 'tavi',  'Tăvi și bidoane',  1),
  ('fl_uzat', 'mobil', 'Colector mobil',   2),
  ('fl_uzat', 'fixa',  'Instalație fixă',  3),
  ('gr_cum', 'manuala',    'Pompă manuală',             1),
  ('gr_cum', 'pneumatica', 'Pompă pneumatică pe butoi', 2),
  ('gr_cum', 'instalatie', 'Instalație cu tambur',      3),
  ('gr_des', 'zilnic',     'Zilnic',                        1),
  ('gr_des', 'saptamanal', 'De câteva ori pe săptămână',    2),
  ('gr_des', 'rar',        'Rar',                           3),
  ('ab_cum', 'bidoane', 'Bidoane',                  1),
  ('ab_cum', 'butoi',   'Butoi sau IBC cu pompă',   2),
  ('ab_cum', 'fixa',    'Instalație fixă',          3),
  ('ab_cum', 'vrea',    'Nu încă, dar vrea',        4),
  ('ab_cant', 'mic',   'Sub 200 l',    1),
  ('ab_cant', 'mediu', '200–1.000 l',  2),
  ('ab_cant', 'mare',  'Peste 1.000 l', 3),
  ('vp_pistoale', 'cupa', 'Cu cupă, clasice',          1),
  ('vp_pistoale', 'hvlp', 'HVLP',                      2),
  ('vp_pistoale', 'aa',   'Air-assisted sau airless',  3),
  ('vp_cabina', 'nu',    'Nu are',      1),
  ('vp_cabina', 'veche', 'Veche',       2),
  ('vp_cabina', 'buna',  'Performantă', 3),
  ('vp_masini', 'v5',   'Sub 5',    1),
  ('vp_masini', 'v15',  '5–15',     2),
  ('vp_masini', 'v15p', 'Peste 15', 3),
  ('ac_cum', 'cupa',   'Pistol cu cupă',          1),
  ('ac_cum', 'pompa',  'Pompă pe butoi',          2),
  ('ac_cum', 'extern', 'Trimite în altă parte',   3),
  ('ac_des', 'saptamanal', 'Săptămânal',        1),
  ('ac_des', 'lunar',      'Câteva pe lună',    2),
  ('ac_des', 'sezonier',   'Sezonier',          3);
