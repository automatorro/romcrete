"""Citește din Graco Partner Portal, într-o fereastră în care te loghezi tu.

Navighează numai prin adrese: nu apasă niciun buton, deci nu pune nimic în coș.
"""

import argparse
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlsplit

from parsare import adresa_categorie, adresa_produs, ascunde_preturi
import stare  # noqa: F401 — pune ieșirea pe UTF-8

BAZA = "https://partnerportal.graco.com"
CATEGORIE_SONDAJ = f"{BAZA}/Components-%26-Accessories/c/Components-%26-Accessories"
DATE = Path(__file__).resolve().parent / "date"
PAUZA = 2.0  # secunde între pagini: o singură pagină odată, fără grabă

PAROLA = "input[type='password']:visible"
CAPTCHA = ".g-recaptcha:visible, .h-captcha:visible, #captcha:visible, #challenge-form:visible"


class Blocat(Exception):
    """Portalul a refuzat cererea sau cere captcha. Ne oprim, nu ocolim."""


@contextmanager
def deschide():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        # Context temporar: parola și sesiunea dispar odată cu fereastra.
        browser = pw.chromium.launch(headless=False)
        try:
            page = browser.new_context().new_page()
            page.goto(BAZA, wait_until="domcontentloaded")
            input("Loghează-te în fereastra deschisă, apoi apasă Enter aici… ")
            yield page
        finally:
            browser.close()


def mergi(page, url: str) -> None:
    tinta = urlsplit(url)
    if (tinta.scheme, tinta.netloc) != ("https", urlsplit(BAZA).netloc):
        raise ValueError(f"Adresa nu e din portal: {url}")
    while True:
        time.sleep(PAUZA)
        raspuns = page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        try:
            page.wait_for_load_state("networkidle", timeout=10_000)
        except Exception:
            pass  # unele pagini nu se liniștesc niciodată; mergem cu ce s-a încărcat
        if raspuns and raspuns.status in (403, 429):
            raise Blocat(f"Portalul a răspuns {raspuns.status} la {url}")
        if page.locator(PAROLA).count():
            input("Portalul cere din nou autentificarea. Loghează-te, apoi apasă Enter… ")
            continue
        if page.locator(CAPTCHA).count():
            raise Blocat(f"Portalul cere captcha la {url}")
        return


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extragere din Graco Partner Portal.")
    comenzi = parser.add_subparsers(dest="comanda", required=True)
    s = comenzi.add_parser("sondaj", help="salvează două pagini de probă (fără prețuri) și lista de categorii")
    s.add_argument("--categorie", default=CATEGORIE_SONDAJ, help="adresa unei liste de produse")
    s.add_argument("--produs", help="adresa unui produs (implicit: primul din listă)")
    comenzi.add_parser("categorii", help="scrie date/categorii.txt")
    args = parser.parse_args(argv)

    try:
        with deschide() as page:
            if args.comanda == "sondaj":
                sondaj(page, args.categorie, args.produs, DATE)
            mergi(page, f"{BAZA}/")
            categorii(page, DATE)
    except Blocat as e:
        print(f"Oprit: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
