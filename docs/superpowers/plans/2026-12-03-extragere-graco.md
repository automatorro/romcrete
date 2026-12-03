# Extragere Graco Partner Portal: plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Script Python care scrie într-un Excel echipamentele și accesoriile din partnerportal.graco.com, fără prețul net.

**Architecture:** Citirea textului și a adreselor stă în funcții pure, testate fără browser. Progresul și Excelul stau separat. Un singur fișier folosește Playwright, într-o fereastră vizibilă în care utilizatorul se loghează.

**Tech Stack:** Python 3.14, Playwright 1.65, openpyxl 3.1, `unittest`. Nimic nou de instalat în afară de, eventual, `python -m playwright install chromium`.

**Spec:** `docs/superpowers/specs/2026-12-03-extragere-graco-design.md`

## Global Constraints

- Prețul net și discountul nu se citesc și nu se salvează, nici în paginile salvate pentru calibrare.
- O singură pagină odată, cu pauză de 2 secunde între pagini.
- Parola și sesiunea nu se salvează pe disc (context de browser nepersistent, fără `storage_state`).
- Fără click pe butoane de coș sau comandă. Navigare doar prin adrese.
- La captcha sau blocaj (HTTP 403/429) scriptul se oprește. Nu ocolește.
- Rezultatele stau în `scripts/graco/date/`, trecut în `.gitignore`.
- Ce nu se găsește rămâne gol și intră în `date/erori.txt`.
- Mesajele către utilizator sunt în română.
- Commit doar dacă utilizatorul îl cere.

## Review Focus

- Produs fără „List price”, doar cu preț net: prețul de listă rămâne gol (Task 1).
- Sesiune expirată: pagina de login nu se salvează ca produs (Task 1, Task 3).
- Oprire în timpul scrierii: ultima linie stricată din progres se ignoră (Task 2).
- Același produs în două categorii: un singur rând (Task 2).
- Excel deschis în timpul exportului: se scrie sub alt nume, cu mesaj (Task 2).

## Fișiere

| Fișier | Rol |
|---|---|
| `scripts/graco/parsare.py` | funcții pure |
| `scripts/graco/stare.py` | progres JSONL și Excel |
| `scripts/graco/extrage.py` | comenzile cu browser |
| `scripts/graco/test_graco.py` | teste |
| `scripts/graco/README.md` | cum se rulează |

Test: `python -m unittest discover -s scripts/graco -v`

---

### Task 1: Citirea textului și a adreselor

**Files:** Create `scripts/graco/parsare.py`, `scripts/graco/test_graco.py`

**Produces:**
- `citeste_produs(text: str, titlu: str, firimituri: list[str]) -> dict | None`, cu cheile `cod, denumire, categorie, subcategorie, pret_lista_eur, unitate`; `None` dacă textul nu are „Product number”.
- `total_rezultate(text: str) -> int | None`
- `adresa_categorie(url: str) -> bool` (conține `/c/`), `adresa_produs(url: str) -> bool` (conține `/p/`, de confirmat la sondaj)
- `ascunde_preturi(html: str) -> str`: orice sumă cu `€`, `$`, `EUR`, `USD` devine `0.00`; orice procent devine `0%`.

- [ ] **Step 1: Testele**

```python
TEXT = """0.9 M (3 ft) Insulated Heated Hose
Product number 19M410
Graco heated hoses are designed to give accurate temperature.
€1,712.40 EUR / EA
List price  €2,854.00 EUR | Discount 40.0%
Pricing is subject to change."""
CALE = ["Home", "Components & Accessories", "Hose, Pipe, Tubing & Accessories", "Hoses", "0.9 M (3 ft) Insulated Heated Hose"]

def test_produs(self):
    p = citeste_produs(TEXT, CALE[-1], CALE)
    self.assertEqual(p["cod"], "19M410")
    self.assertEqual(p["pret_lista_eur"], 2854.00)
    self.assertEqual(p["unitate"], "EA")
    self.assertEqual(p["categorie"], "Components & Accessories")
    self.assertEqual(p["subcategorie"], "Hose, Pipe, Tubing & Accessories / Hoses")
    self.assertNotIn(1712.40, p.values())

def test_fara_pret_de_lista(self):
    p = citeste_produs("Product number 19M410\n€1,712.40 EUR / EA", "X", CALE)
    self.assertIsNone(p["pret_lista_eur"])

def test_pagina_de_login(self):
    self.assertIsNone(citeste_produs("Sign in\nPassword", "Login", []))

def test_total(self):
    self.assertEqual(total_rezultate("SHOWING 1-20 OF 4696 RESULTS"), 4696)

def test_ascunde_preturi(self):
    out = ascunde_preturi("<b>€1,712.40 EUR</b> Discount 40.0% Product number 19M410")
    self.assertNotIn("1,712", out)
    self.assertNotIn("40.0", out)
    self.assertIn("19M410", out)
```

- [ ] **Step 2:** Rulează testele. Expected: FAIL, modulul nu există.
- [ ] **Step 3:** Implementează în `parsare.py`, doar cu biblioteca standard.
- [ ] **Step 4:** Rulează testele. Expected: PASS.

### Task 2: Progres și Excel

**Files:** Create `scripts/graco/stare.py`; modify `test_graco.py`, `.gitignore` (adaugă `/scripts/graco/date/`)

**Produces:**
- `adauga(cale: Path, rand: dict) -> None` (o linie JSON, UTF-8)
- `incarca(cale: Path) -> dict[str, dict]`, după `cod`, ultima apariție câștigă
- `scrie_excel(randuri: list[dict], cale: Path) -> Path`, întoarce calea scrisă efectiv
- `COLOANE`: `cod, denumire, categorie, subcategorie, descriere, pret_lista_eur, unitate, poza, adresa, citit_la`

- [ ] **Step 1:** Teste, în director temporar:
  - `test_dubluri`: două `adauga` cu același cod → `len(incarca(...)) == 1`.
  - `test_linie_stricata`: un rând bun urmat de `{"cod": "A` → `incarca` întoarce 1 rând, fără excepție.
  - `test_excel`: antetul este `COLOANE`; codul `"0012"` rămâne text; denumirea `"=1+1"` are `data_type == "s"`.
  - `test_excel_deschis`: `Workbook.save` simulat să arunce `PermissionError` prima dată → calea întoarsă diferă de cea cerută și există.
- [ ] **Step 2:** Rulează. Expected: FAIL.
- [ ] **Step 3:** Implementează `stare.py` și linia din `.gitignore`.
- [ ] **Step 4:** Rulează. Expected: PASS. `git check-ignore scripts/graco/date/x` întoarce calea.

### Task 3: Browser, sondaj și categorii

**Files:** Create `scripts/graco/extrage.py`, `scripts/graco/README.md`; modify `test_graco.py`

**Consumes:** Task 1.

**Produces:**
- `deschide() -> context manager care dă o Page`: Chromium vizibil, merge la portal, așteaptă Enter după login.
- `mergi(page, url) -> None`: pauză 2 s, navigare, `Blocat` la 403/429 sau captcha, așteaptă re-login dacă apare formularul de parolă.
- `python scripts/graco/extrage.py sondaj <url_categorie> <url_produs>`: salvează în `date/sondaj/` HTML-ul trecut prin `ascunde_preturi` și lista de legături.
- `python scripts/graco/extrage.py categorii`: scrie `date/categorii.txt`, câte un rând `adresa<TAB>nume`; rândurile cu `#` se ignoră.

- [ ] **Step 1:** Test `test_categorii_txt`: `citeste_categorii("# x\nhttps://a/c/1\tPompe\n\n") == [("https://a/c/1", "Pompe")]`.
- [ ] **Step 2:** Rulează. Expected: FAIL.
- [ ] **Step 3:** Implementează comenzile și README-ul. Importul Playwright stă în funcții, ca testele să nu pornească browserul.
- [ ] **Step 4:** Rulează testele (PASS) și `extrage.py --help` (afișează comenzile).
- [ ] **Step 5 (utilizatorul):** rulează `sondaj` și `categorii`. Se verifică în `date/sondaj/` că nu apare nicio sumă reală.

### Task 4: Produsele și proba pe 20

**Files:** Modify `extrage.py`, `parsare.py`, `test_graco.py`, `README.md`

**Consumes:** `date/sondaj/` de la Task 3, funcțiile din Task 1 și 2.

**Produces:** `extrage.py produse [--limita N]` și `extrage.py excel`.

- [ ] **Step 1:** Din sondaj, stabilește selectorii (titlu, firimituri, descriere, poză), forma adresei de produs și paginarea. Adaugă testele pentru ce diferă de presupunerile din Task 1.
- [ ] **Step 2:** Rulează. Expected: FAIL pentru testele noi.
- [ ] **Step 3:** Implementează: adună adresele din categoriile păstrate în `date/adrese.txt`; sare peste adresele deja citite; `adauga` după fiecare produs; erorile în `date/erori.txt`; se oprește după 5 pagini la rând fără „Product number”. Dacă numărul de adrese adunate dintr-o categorie diferă de `total_rezultate`, scrie în erori.
- [ ] **Step 4:** Rulează testele. Expected: PASS.
- [ ] **Step 5 (utilizatorul):** `produse --limita 20`, apoi `excel`. Compară 5 rânduri cu portalul. Abia apoi rularea completă.
