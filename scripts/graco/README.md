# Extragere din Graco Partner Portal

Scoate echipamentele și accesoriile într-un Excel, cu preț de listă. Prețul net și discountul nu se citesc.

Informațiile din portal sunt confidențiale. Rezultatele stau în `date/`, care nu intră în git. Nu le trimite în afara firmei.

## Pregătire

Python 3.14 cu `playwright` și `openpyxl`:

    python -m pip install playwright openpyxl
    python -m playwright install chromium

## Pasul 1: sondaj (o singură dată)

Din folderul `scripts/graco`:

    python extrage.py sondaj

Se deschide o fereastră de browser. Te loghezi, revii în terminal și apeși Enter. Scriptul scrie:

- `date/sondaj/`: o pagină de listă și una de produs, cu prețurile șterse;
- `date/categorii.txt`: categoriile găsite.

În `categorii.txt` șterge tot ce nu e echipament sau accesoriu. Dacă păstrezi o categorie-părinte, nu mai ai nevoie de subcategoriile ei.

## Pasul 2: listele de produse

    python extrage.py liste

Citește toate listele din categoriile păstrate în `categorii.txt` și scrie `date/graco.xlsx`: cod, denumire, categorie, subcategorie, poză, adresă. Durează câteva minute. Rădăcina catalogului și broșurile sunt sărite.

Dacă se întrerupe, rulează din nou: categoriile terminate nu se recitesc. Ca să recitești tot, șterge `date/categorii-gata.txt`. Eventualele lipsuri sunt notate în `date/erori.txt`.

## Pasul 3: ce putem vinde

    python selectie.py

Nu deschide browserul. Din ce s-a citit scrie `date/ce-putem-vinde.xlsx`:

- **Ce putem vinde:** familiile de produse pe domenii, la ce folosesc, cine le-ar cere, câte sunt și exemple de coduri;
- **Produse:** produsele păstrate, de filtrat și căutat după cod.

Rămâne ce poate cere un client de sine stătător. Fitingurile, șuruburile, garniturile, furtunurile, duzele și trusele de piese ies, dar nu se șterg: toate rămân în `date/produse.jsonl`. Regula și descrierile sunt în `selectie.py`; descrierile sunt scrise de noi și trebuie verificate de cineva care cunoaște produsele.

## Când vine o cerere: căutare în portal

    python extrage.py cauta Pulse

Citește rezultatele căutării din portal și scrie `date/cautare-pulse.xlsx`. Prima coloană spune dacă produsul era deja în listele citite. Pentru mai multe cuvinte folosește ghilimele: `python extrage.py cauta "grease jockey"`.

## Prețuri

Nu se citesc din paginile produselor. De verificat în portal: Pricing → Price files.

## Dacă se oprește

La captcha sau refuz din partea portalului scriptul se oprește. Nu îl porni imediat din nou; așteaptă și verifică întâi că portalul merge normal din Chrome.

## Teste

    python -m unittest discover -v
