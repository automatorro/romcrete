"""Citește din Graco Partner Portal, într-o fereastră în care te loghezi tu.

Navighează numai prin adrese: nu apasă niciun buton, deci nu pune nimic în coș.
"""

import argparse
import re
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote_plus, unquote, urlsplit

from openpyxl import Workbook

from parsare import adresa_categorie, adresa_produs, ascunde_preturi, rand_din_lista, total_rezultate
from stare import adauga, incarca, salveaza, scrie_excel, text_ramane_text  # importul pune și ieșirea pe UTF-8

BAZA = "https://partnerportal.graco.com"
CATEGORIE_SONDAJ = f"{BAZA}/Components-%26-Accessories/c/Components-%26-Accessories"
DATE = Path(__file__).resolve().parent / "date"
PAUZA = 2.0  # secunde între pagini: o singură pagină odată, fără grabă
PE_PAGINA = 56  # cel mai mult cât oferă portalul într-o listă
GRILA = ":is(#product-grid, ul.product__grid)"  # lista unei categorii, respectiv a unei căutări

PAROLA = "input[type='password']:visible"
CAPTCHA = ".g-recaptcha:visible, .h-captcha:visible, #captcha:visible, #challenge-form:visible"


class Blocat(Exception):
    """Portalul a refuzat cererea sau cere captcha. Ne oprim, nu ocolim."""


def prima_pagina(page) -> None:
    """Prima încărcare. Dacă întârzie, fereastra rămâne deschisă și continui de mână."""
    from playwright.sync_api import Error

    print("Deschid portalul…", flush=True)
    try:
        page.goto(BAZA, wait_until="commit", timeout=90_000)
    except Error as e:
        print(f"Pagina nu s-a încărcat ({str(e).splitlines()[0]}).")
        print(f"În fereastra deschisă scrie adresa {BAZA} sau apasă Reload, apoi loghează-te.")


@contextmanager
def deschide():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        # Context temporar: parola și sesiunea dispar odată cu fereastra.
        browser = pw.chromium.launch(headless=False)
        try:
            page = browser.new_context().new_page()
            prima_pagina(page)
            input("Loghează-te în fereastra deschisă, apoi apasă Enter aici… ")
            yield page
        finally:
            browser.close()


def mergi(page, url: str) -> None:
    tinta = urlsplit(url)
    if (tinta.scheme, tinta.netloc) != ("https", urlsplit(BAZA).netloc):
        raise ValueError(f"Adresa nu e din portal: {url}")
    from playwright.sync_api import Error

    incercari = 0
    while True:
        time.sleep(PAUZA)
        incercari += 1
        try:
            raspuns = page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        except Error:
            # Portalul mai făcea o redirecționare a lui (de regulă imediat după login).
            if incercari >= 3:
                raise
            _asteapta_linistea(page)
            continue
        _asteapta_linistea(page)
        if raspuns and raspuns.status in (403, 429):
            raise Blocat(f"Portalul a răspuns {raspuns.status} la {url}")
        if page.locator(PAROLA).count():
            input("Portalul cere din nou autentificarea. Loghează-te, apoi apasă Enter… ")
            incercari = 0
            continue
        if page.locator(CAPTCHA).count():
            raise Blocat(f"Portalul cere captcha la {url}")
        ajuns = urlsplit(page.url).path
        if ajuns in ("/", "/login") and tinta.path not in ("", "/", "/login"):
            if incercari >= 3:
                raise RuntimeError(f"Portalul trimite pe {ajuns} în loc de {url}")
            continue
        return


def _asteapta_linistea(page) -> None:
    try:
        page.wait_for_load_state("networkidle", timeout=10_000)
    except Exception:
        pass  # unele pagini nu se liniștesc niciodată; mergem cu ce s-a încărcat


def ruleaza(page, actiune) -> bool:
    """Execută; la eroare fereastra rămâne deschisă, deci nu te loghezi din nou."""
    while True:
        try:
            actiune()
            return True
        except Blocat as e:
            print(f"Oprit: {e}")
            input("Nu reîncerc. Apasă Enter ca să închid fereastra… ")
            return False
        except Exception as e:
            print(f"Eroare: {str(e).splitlines()[0] if str(e) else type(e).__name__}")
            if page.is_closed():
                return False
            if input("Fereastra rămâne deschisă. Enter = reîncearcă, q = închide: ").strip().lower() == "q":
                return False


def legaturi(page) -> list[tuple[str, str]]:
    perechi = page.eval_on_selector_all(
        "a[href]", "els => els.map(e => [e.href, e.textContent.replace(/\\s+/g, ' ').trim()])"
    )
    return list(dict.fromkeys((url, text) for url, text in perechi))


def nume_categorie(url: str) -> str:
    """Calea din adresă, de dinainte de „/c/”: „Components & Accessories / Hoses”."""
    cale = urlsplit(url).path.split("/c/")[0]
    return " / ".join(unquote(p.replace("-", " ")) for p in cale.split("/") if p)


def citeste_categorii(text: str) -> list[tuple[str, str]]:
    categorii = []
    for linie in text.splitlines():
        linie = linie.strip()
        if linie and not linie.startswith("#"):
            url, _, nume = linie.partition("\t")
            categorii.append((url.strip(), nume.strip()))
    return categorii


def categorii(page, dest: Path) -> Path:
    """Scrie categoriile din pagina curentă. Nu suprascrie un fișier deja editat."""
    gasite = {}
    for url, _ in legaturi(page):
        url = url.split("#")[0].split("?")[0]
        if adresa_categorie(url) and urlsplit(url).netloc == urlsplit(BAZA).netloc:
            gasite[url] = nume_categorie(url)

    cale = dest / "categorii.txt"
    if cale.exists():
        cale = dest / "categorii-nou.txt"
    dest.mkdir(parents=True, exist_ok=True)
    antet = "# Șterge (sau pune # în față la) tot ce nu e echipament ori accesoriu.\n"
    randuri = "".join(f"{url}\t{nume}\n" for url, nume in sorted(gasite.items(), key=lambda x: x[1]))
    cale.write_text(antet + randuri, encoding="utf-8")
    print(f"{len(gasite)} categorii în {cale}")
    return cale


def _salveaza_pagina(page, dest: Path, nume: str) -> None:
    for sufix, continut in (
        (".html", page.content()),
        (".txt", page.inner_text("body")),
        ("-legaturi.txt", "\n".join(f"{url}\t{text}" for url, text in legaturi(page))),
    ):
        (dest / f"{nume}{sufix}").write_text(ascunde_preturi(continut), encoding="utf-8")


def sondaj(page, url_categorie: str, url_produs: str | None, dest: Path) -> None:
    """Salvează o pagină de listă și una de produs, fără prețuri, ca să se calibreze citirea."""
    dosar = dest / "sondaj"
    dosar.mkdir(parents=True, exist_ok=True)
    mergi(page, url_categorie)
    _salveaza_pagina(page, dosar, "categorie")
    url_produs = url_produs or next((url for url, _ in legaturi(page) if adresa_produs(url)), None)
    if not url_produs:
        print("Nu am recunoscut niciun produs în listă. Reia cu: python extrage.py sondaj --produs <adresa>")
        return
    mergi(page, url_produs)
    _salveaza_pagina(page, dosar, "produs")
    print(f"Sondajul e în {dosar}")


def categorii_de_citit(toate: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Fără rădăcina catalogului (le conține pe toate) și fără broșuri."""
    return [(u, n) for u, n in toate if not u.endswith("/c/root") and "/Brochures/" not in u]


def _produse_din_pagina(page) -> list[dict]:
    return page.eval_on_selector_all(
        f"{GRILA} .product-item",
        """carduri => carduri.map(c => {
            const a = c.querySelector('a.thumb'), nume = c.querySelector('a.name'), img = c.querySelector('img');
            return {
                cod: a?.dataset.productCode || '',
                denumire: nume?.textContent || '',
                adresa: (nume || a)?.href || '',
                poza: img?.src || '',
            };
        })""",
    )


def _citeste_lista(page, adresa_pagina, nume: str, jsonl: Path, erori: Path) -> None:
    """Toate paginile unei liste (categorie sau căutare); adresa_pagina(numar) dă adresa fiecăreia."""
    vazute: set[str] = set()
    numar = total = 0
    while True:
        mergi(page, adresa_pagina(numar))
        grila = page.locator(GRILA).first
        if not grila.count():
            if numar == 0:
                # Lista rămâne necitită: categoria nu trece la „gata”.
                raise RuntimeError(f"Pagina „{nume}” nu are listă de produse: {page.url}")
            break
        # Categoriile spun totalul într-un atribut; căutarea doar în „Showing … of N results”.
        anuntat = grila.get_attribute("data-total-results-size")
        total = int(anuntat) if anuntat else total_rezultate(page.inner_text("body")) or total
        noi = [p for p in _produse_din_pagina(page) if p["cod"] and p["cod"] not in vazute]
        if not noi:
            break
        for produs in noi:
            vazute.add(produs["cod"])
            adauga(jsonl, rand_din_lista(**produs))
        numar += 1
        print(f"  {nume}: {len(vazute)} din {total}", flush=True)
        if len(vazute) >= total:
            break
    if len(vazute) < total:
        erori.parent.mkdir(parents=True, exist_ok=True)
        with erori.open("a", encoding="utf-8") as f:
            f.write(f"{nume}: citite {len(vazute)} din {total} ({adresa_pagina(0)})\n")
        print(f"  Atenție: lipsesc produse din „{nume}”; vezi erori.txt.")


def cauta(page, termen: str, dest: Path) -> Path:
    """Rezultatele căutării din portal, cu coloana care spune dacă produsul era deja în listele citite."""
    scurt = re.sub(r"\W+", "-", termen.lower()).strip("-")
    jsonl = dest / f"cautare-{scurt}.jsonl"
    jsonl.unlink(missing_ok=True)

    def adresa_pagina(numar: int) -> str:
        # Forma din legăturile de paginare; cu doar „text=…&page=N” portalul repetă prima pagină.
        t = quote_plus(termen)
        return f"{BAZA}/search?q={t}%3Arelevance&text={t}&sort=relevance&pageSize={PE_PAGINA}&page={numar}"

    try:
        _citeste_lista(page, adresa_pagina, f"căutare {termen}", jsonl, dest / "erori.txt")
    except RuntimeError:
        (dest / "sondaj").mkdir(parents=True, exist_ok=True)
        _salveaza_pagina(page, dest / "sondaj", "cautare")
        raise

    avute = incarca(dest / "produse.jsonl")
    gasite = sorted(incarca(jsonl).values(), key=lambda r: (r["cod"] in avute, r["categorie"], r["denumire"]))
    carte = Workbook()
    foaie = carte.active
    foaie.title = "Căutare"
    chei = ("cod", "denumire", "categorie", "subcategorie", "adresa", "poza")
    foaie.append(["in_listele_citite", *chei])
    for r in gasite:
        foaie.append(["da" if r["cod"] in avute else "nu", *(r.get(c) for c in chei)])
    text_ramane_text(foaie)
    for litera, latime in zip("ABCDEFG", (18, 14, 70, 28, 55, 40, 40)):
        foaie.column_dimensions[litera].width = latime
    foaie.freeze_panes = "C2"
    foaie.auto_filter.ref = foaie.dimensions
    cale = salveaza(carte, dest / f"cautare-{scurt}.xlsx")
    print(f"{len(gasite)} rezultate, din care {sum(r['cod'] not in avute for r in gasite)} nu erau în liste: {cale}")
    return cale


def liste(page, dest: Path) -> None:
    """Citește listele categoriilor din categorii.txt. Nu deschide paginile produselor."""
    fisier = dest / "categorii.txt"
    if not fisier.exists():
        raise RuntimeError("Lipsește date/categorii.txt. Rulează întâi: python extrage.py sondaj")
    gata_fisier = dest / "categorii-gata.txt"
    gata = set(gata_fisier.read_text(encoding="utf-8").split()) if gata_fisier.exists() else set()

    for url, nume in categorii_de_citit(citeste_categorii(fisier.read_text(encoding="utf-8"))):
        if url in gata:
            continue
        _citeste_lista(
            page, lambda n: f"{url}?q=%3Aname-asc&page={n}&pageSize={PE_PAGINA}",
            nume or nume_categorie(url), dest / "produse.jsonl", dest / "erori.txt",
        )
        with gata_fisier.open("a", encoding="utf-8") as f:
            f.write(url + "\n")

    randuri = sorted(
        incarca(dest / "produse.jsonl").values(),
        key=lambda r: (r.get("categorie", ""), r.get("subcategorie", ""), r.get("denumire", "")),
    )
    cale = scrie_excel(randuri, dest / "graco.xlsx")
    print(f"{len(randuri)} produse în {cale}")


def sondaj_produs(page, dest: Path) -> None:
    """Un singur produs salvat (fără prețuri), ca să se calibreze citirea detaliilor."""
    produs = next(iter(incarca(dest / "produse.jsonl").values()), None)
    if not produs or (dest / "sondaj" / "produs.html").exists():
        return
    (dest / "sondaj").mkdir(parents=True, exist_ok=True)
    mergi(page, produs["adresa"])
    _salveaza_pagina(page, dest / "sondaj", "produs")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extragere din Graco Partner Portal.")
    comenzi = parser.add_subparsers(dest="comanda", required=True)
    s = comenzi.add_parser("sondaj", help="salvează două pagini de probă (fără prețuri) și lista de categorii")
    s.add_argument("--categorie", default=CATEGORIE_SONDAJ, help="adresa unei liste de produse")
    s.add_argument("--produs", help="adresa unui produs (implicit: primul din listă)")
    comenzi.add_parser("categorii", help="scrie date/categorii.txt")
    comenzi.add_parser("liste", help="citește listele de produse și scrie date/graco.xlsx")
    c = comenzi.add_parser("cauta", help="citește rezultatele unei căutări din portal")
    c.add_argument("termen", help="ce ai scrie în bara de căutare, de exemplu: Pulse")
    args = parser.parse_args(argv)

    with deschide() as page:
        def comanda():
            if args.comanda == "cauta":
                cauta(page, args.termen, DATE)
                return
            if args.comanda == "liste":
                liste(page, DATE)
                sondaj_produs(page, DATE)
                return
            if args.comanda == "sondaj":
                sondaj(page, args.categorie, args.produs, DATE)
            mergi(page, f"{BAZA}/")
            categorii(page, DATE)

        return 0 if ruleaza(page, comanda) else 1


if __name__ == "__main__":
    sys.exit(main())
