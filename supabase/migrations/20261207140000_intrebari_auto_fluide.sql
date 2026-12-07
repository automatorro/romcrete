-- Modulul de întrebări pentru service auto — gestionarea fluidelor.
insert into public.question_sections (id, title, position, open_by_default)
values ('FL', 'Atelierul și fluidele', 2, true);

insert into public.question_groups
  (id, section_id, label, kind, allows_note, position, domains)
values
  ('fl_posturi',   'FL', 'Câte posturi de lucru are?',                             'single', false, 1, '{auto_fluide}'),
  ('fl_schimburi', 'FL', 'Câte schimburi de ulei face pe zi?',                     'single', false, 2, '{auto_fluide}'),
  ('fl_livrare',   'FL', 'Cum ajunge uleiul la mașină?',                           'single', true,  3, '{auto_fluide}'),
  ('fl_fluide',    'FL', 'Ce fluide folosește în cantitate?',                      'multi',  true,  4, '{auto_fluide}'),
  ('fl_evidenta',  'FL', 'Cum știe cât ulei s-a consumat?',                        'single', true,  5, '{auto_fluide}'),
  ('fl_pierderi',  'FL', 'Se întâmplă să lipsească ulei sau să rămână nefacturat?', 'single', true, 6, '{auto_fluide}'),
  ('fl_program',   'FL', 'Ce program de service folosește?',                       'single', true,  7, '{auto_fluide}'),
  ('fl_lucrari',   'FL', 'Are în plan lucrări la atelier?',                        'single', true,  8, '{auto_fluide}');

insert into public.question_options (group_id, id, label, position) values
  ('fl_posturi', 'p12',  '1–2',       1),
  ('fl_posturi', 'p35',  '3–5',       2),
  ('fl_posturi', 'p610', '6–10',      3),
  ('fl_posturi', 'p10p', 'Peste 10',  4),
  ('fl_schimburi', 's5',   'Sub 5',    1),
  ('fl_schimburi', 's15',  '5–15',     2),
  ('fl_schimburi', 's30',  '16–30',    3),
  ('fl_schimburi', 's30p', 'Peste 30', 4),
  ('fl_livrare', 'bidoane',    'Bidoane',                     1),
  ('fl_livrare', 'butoi',      'Butoi cu pompă pe cărucior',  2),
  ('fl_livrare', 'rezervoare', 'Rezervoare și tamburi cu furtun', 3),
  ('fl_fluide', 'motor',      'Ulei de motor',      1),
  ('fl_fluide', 'transmisie', 'Ulei de transmisie', 2),
  ('fl_fluide', 'antigel',    'Antigel',            3),
  ('fl_fluide', 'adblue',     'AdBlue',             4),
  ('fl_fluide', 'vaselina',   'Vaselină',           5),
  ('fl_fluide', 'uzat',       'Ulei uzat',          6),
  ('fl_evidenta', 'nu',      'Nu urmărește',          1),
  ('fl_evidenta', 'hartie',  'Pe hârtie',             2),
  ('fl_evidenta', 'program', 'În programul de service', 3),
  ('fl_evidenta', 'contor',  'Cu contor',             4),
  ('fl_pierderi', 'stie',      'Da, știe cât', 1),
  ('fl_pierderi', 'banuieste', 'Bănuiește',    2),
  ('fl_pierderi', 'nu',        'Nu',           3),
  ('fl_pierderi', 'nustiu',    'Nu știe',      4),
  ('fl_program', 'niciunul', 'Niciunul',                   1),
  ('fl_program', 'excel',    'Excel',                      2),
  ('fl_program', 'dedicat',  'Program dedicat (scrie care)', 3),
  ('fl_lucrari', 'hala',      'Hală nouă', 1),
  ('fl_lucrari', 'extindere', 'Extindere', 2),
  ('fl_lucrari', 'renovare',  'Renovare',  3),
  ('fl_lucrari', 'nimic',     'Nimic',     4);

-- Întrebarea despre capacitate nu se mai pune, deci finanțarea singură trebuie
-- să ajungă pentru „poate cumpăra”. Capacitatea din vizitele vechi contează încă.
create or replace function public.client_feasibility(a jsonb)
returns text
language sql
immutable
as $$
  with c as (
    select
      case a ->> 'plata'
        when 'cash' then 2 when 'rate' then 2 when 'fonduri' then 1
        when 'nupoate' then 0 end as plata,
      case a ->> 'capacitate'
        when 'des' then 2 when 'cateva' then 1 when 'nu' then 0
      end as capacitate
  ), t as (
    select
      plata,
      (plata + coalesce(capacitate, plata))::numeric / 2 as medie
    from c
  )
  select case
    when plata is null then '?'
    when medie >= 1.5 then 'da'
    when medie >= 0.75 then 'blocaj'
    else 'nu'
  end
  from t;
$$;

comment on function public.client_feasibility(jsonb) is
  'Fezabilitatea: modalitatea de plată și, unde există din vizite vechi, cererea pierdută din lipsă de capacitate.';

-- Comun tuturor domeniilor: ce a făcut clientul, nu cât de interesat pare.
insert into public.question_groups
  (id, section_id, label, kind, allows_note, position)
values ('angajament', 'A', 'Ce a acceptat să facă?', 'single', true, 4);

insert into public.question_options (group_id, id, label, position) values
  ('angajament', 'nimic',   'Nimic',                                   1),
  ('angajament', 'cifre',   'Ne dă cifrele de consum sau producție',   2),
  ('angajament', 'demo',    'Demonstrație cu decidentul de față',      3),
  ('angajament', 'oferta',  'A cerut ofertă cu termen',                4),
  ('angajament', 'comanda', 'A confirmat comanda sau avansul',         5);
