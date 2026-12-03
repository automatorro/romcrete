# Catalog: import din fișier

## Scop

Produsele Graco care nu sunt pe shop.romcrete.ro să poată intra în catalogul aplicației, pe măsură ce apar cereri. Primul caz: sistemul Pulse pentru un service auto.

## Abordări

- **A. Fișier SQL rulat de mână.** Rapid, dar de repetat de fiecare dată și fără previzualizare. Respinsă.
- **B. Ecran „Import din fișier” în aplicație. Aleasă:** se folosește la orice cerere viitoare.
- **C. Catalog Graco separat, cu căutare.** Util mai târziu, dacă agenții trebuie să caute singuri. Prea mult acum.

## Cum se folosește

1. Catalog → **Import din fișier** (doar conducerea, ca importul din magazin).
2. Încarci un Excel: `ce-putem-vinde.xlsx` sau `cautare-….xlsx`.
3. Alegi foaia, apoi grupele (la „Pulse” rolurile, la „Produse” familiile). La început nu e bifată niciuna.
4. Vezi câte produse sunt noi și câte există deja, cu lista lor.
5. Apeși **Adaugă în catalog**.

## Ce primește un produs nou

| Câmp | Valoare |
|---|---|
| cod | codul Graco |
| denumire | în engleză, ca în portal |
| categorie | „Pulse — Comunicație” (foaia Pulse), familia (foaia Produse), subcategoria (căutare) |
| descriere | „La ce folosește”, în română, dacă fișierul o are |
| unitate | buc |
| preț | **la cerere** |
| TVA | cel al firmei |
| stare | **activ** (propunerea mea: se poate pune pe ofertă imediat) |
| adresa de magazin | goală |
| detalii | sursa „graco” și adresa din portal |

## Reguli

- Se adaugă doar codurile care nu există deja în catalog (fără diferență între litere mari și mici). Pozițiile existente nu se modifică deloc.
- Nimic nu se șterge și nu se dezactivează.
- Fără adresă de magazin, importul din shop nu le marchează „nu mai apare în magazin”. Dacă un cod apare ulterior în magazin, importul din shop îl recunoaște după cod și îi completează prețul și adresa; denumirea rămâne cea în engleză.
- Cel mult 500 de produse într-un import: pagina de catalog le încarcă pe toate deodată.
- Fișier de cel mult 4 MB (limita de trimitere se ridică de la 2 MB).
- Prețurile din fișier, dacă ar exista, se ignoră.
- Rândurile fără cod sau fără denumire se sar și se arată.

## Ce nu intră

Prețul de listă (după ce vedem „Price files”), pozele, traducerea denumirilor, catalogul de referință separat.

## Cum verificăm

Teste pentru citirea fișierului și pentru planul de import (nou, existent, dublat în fișier, fără cod). Apoi, în aplicație, importul grupei „Comunicație” din foaia Pulse și verificarea că apare în catalog și se poate pune pe o ofertă.

## De hotărât la implementare

Aspectul ecranului urmează importul de clienți și componentele existente. Textele sunt în română.
