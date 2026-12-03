# Extragerea echipamentelor și accesoriilor din Graco Partner Portal

## Scop

Echipamentele și accesoriile pe care Romcrete le poate vinde, inclusiv cele care lipsesc din shop.romcrete.ro, într-un fișier Excel din care vor intra apoi în aplicație. Fără piese de schimb și fără restul portofoliului.

## Abordări

- **A. Lista de prețuri de la Graco.** Cea mai sigură, dar durează cel puțin o lună. Respinsă acum; rămâne bună pentru verificare când ajunge.
- **B. Script Python care parcurge portalul. Aleasă.**
  - Cu Playwright, într-o fereastră în care te loghezi tu: aleasă, parola nu ajunge în script.
  - Cu cereri directe și cookie-urile copiate din Chrome: mai rapidă, dar fragilă și cu cookie-uri de umblat manual.

## Ce face scriptul

1. Deschide o fereastră de browser. Te loghezi tu și apeși Enter în terminal.
2. Citește arborele de categorii și îl scrie într-un fișier. Ștergi din el ce nu e echipament sau accesoriu.
3. Parcurge listele categoriilor rămase și adună adresele produselor, fără dubluri.
4. Deschide fiecare produs și citește datele.
5. Scrie fișierul Excel.

## Coloane

Cod Graco, denumire (în engleză, ca în portal), categorie, subcategorie, descriere, preț de listă în EUR, unitate, adresa pozei, adresa paginii, data citirii.

**Prețul net și discountul nu se citesc și nu se salvează.**

## Reguli

- O singură pagină odată, cu pauză între pagini. Doar „Components & Accessories” are 4696 de rezultate, deci o rulare completă poate dura câteva ore.
- Progresul se salvează după fiecare produs; la repornire continuă de unde a rămas.
- Dacă portalul cere din nou autentificarea, scriptul se oprește și așteaptă. Dacă apare un blocaj sau un captcha, se oprește. Nu îl ocolește.
- Nu adaugă nimic în coș și nu apasă pe butoane de comandă.
- Ce nu găsește rămâne gol și apare într-o listă de erori. Nu inventează.
- Parola și sesiunea nu se salvează pe disc.
- Scriptul stă în `scripts/graco/`. Fișierele rezultate stau în `scripts/graco/date/`, trecut în `.gitignore`.

## Cum verificăm

Întâi o rulare de probă pe 20 de produse, comparată de tine cu portalul. Abia apoi rularea completă.

## Nu intră acum

Importul în aplicație. Îl proiectăm după ce vedem datele reale: cursul EUR→lei și TVA, produsele care există deja (după cod), pozele și traducerea denumirilor.

## De aflat la rularea de probă

- Care categorii din meniul „Products” sunt echipamente.
- Dacă listele arată deja prețul de listă (atunci nu mai deschidem fiecare produs decât pentru descriere).
- Dacă pozele se pot descărca fără autentificare.

## Risc asumat

Condițiile portalului declară informațiile confidențiale și limitează folosirea la activitatea de distribuitor. Extragerea automată nu e menționată în textul citit. Riscul privește contul și relația de distribuție; un OK scris de la Graco îl reduce.

## Schimbări după sondaj (3 decembrie 2026, aprobate)

- Scopul precizat: să se știe ce se poate vinde (exemplul care a pornit cererea: Pulse, monitorizarea consumului de ulei), nu un catalog complet gata de ofertare.
- Se citesc doar listele (cod, denumire, categorie, subcategorie, poză, adresă). Prețul de listă și descrierea nu se mai citesc din paginile produselor; întâi se verifică Pricing → Price files.
- `selectie.py` scrie `date/ce-putem-vinde.xlsx`: familii pe domenii și produsele păstrate. Rămâne ce poate cere un client de sine stătător; din accesorii intră ce are „Pulse” în nume, controlere, contoare, senzori de nivel, agitatoare, ungere centralizată, încălzitoare, compresoare.
- Pasul 4 din plan (detaliile fiecărui produs) este suspendat.
