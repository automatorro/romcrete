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

## Pasul 2: extragerea produselor

Se adaugă după sondaj.

## Dacă se oprește

La captcha sau refuz din partea portalului scriptul se oprește. Nu îl porni imediat din nou; așteaptă și verifică întâi că portalul merge normal din Chrome.

## Teste

    python -m unittest discover -v
