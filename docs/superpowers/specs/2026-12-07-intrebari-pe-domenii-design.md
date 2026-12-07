# Întrebări de vizită și interpretare, pe domenii

## Scop
Fiecare domeniu primește întrebări proprii cu variante de răspuns și reguli
proprii de interpretare. Domeniile se iau pe rând; primul este `auto_fluide`.

## Abordări
1. **Trunchi comun + modul pe domeniu (aleasă).** Rapoartele rămân comparabile.
2. Chestionar separat complet pe domeniu: 9 variante de întreținut.
3. Doar variante în plus la întrebările existente: întrebările rămân de construcții.

## Trunchi comun
Interes, decident, termen, pas următor, etapă, obiecții și **finanțare** (`plata`,
readusă în formular). „Poate cumpăra” se calculează de îndată ce se știe finanțarea.

## Ce îl mai desparte de cumpărare
Pe fișa firmei și în lista de firme, în locul etichetei „poate cumpăra”:
primul lucru care lipsește (cifrele problemei, decidentul, motivul, plata, un pas
concret), din `src/lib/bariera.ts`. Întrebare comună nouă: `angajament`.
Rapoartele folosesc încă vechile categorii.

## Modulul `auto_fluide`
Grupuri `fl_posturi`, `fl_schimburi`, `fl_livrare`, `fl_fluide`, `fl_evidenta`,
`fl_pierderi`, `fl_program`, `fl_lucrari`, în secțiunea „Atelierul și fluidele”.
Se ascund `dece` și `utilaj`, scrise pentru mecanizare.

Reguli (praguri presupuse, de corectat după primele vizite), afișate pe fișa firmei:
- pierdere bănuită sau necunoscută → măsurare 30 de zile, ulei cumpărat vs. facturat;
- peste 5 posturi sau program dedicat → Pulse Pro cu monitorizarea rezervoarelor;
- altfel, până la 5 posturi → contoare pe 1–2 uleiuri, pe un singur post;
- program dedicat → integrarea merge la echipa tehnică;
- hală nouă, extindere sau renovare → de urmărit acum (nu schimbă scorul A/B/C).

## Domeniul următor
O migrație cu grupurile `<prefix>_*`, o funcție de recomandare ca
`src/lib/recomandare-fluide.ts` și lista lui de „ce mai e de aflat”.

## Neacoperit încă
Amortizarea depinde de `manopera`, întrebare scoasă din formular. De decis separat.
