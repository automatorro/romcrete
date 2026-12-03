"""Citirea textului și a adreselor din portal. Fără browser și fără rețea.

Din prețuri se citește doar „List price”. Prețul net și discountul nu se citesc.
"""

import re
from urllib.parse import unquote, urlsplit

COD = re.compile(r"Product number\s*:?\s*([A-Za-z0-9][A-Za-z0-9\-./]*)", re.I)
PRET_LISTA = re.compile(r"List price\s*:?\s*(?:€|EUR)?\s*(\d[\d.,]*\d|\d)", re.I)
UNITATE = re.compile(r"(?:EUR|€)\s*/\s*([A-Za-z]{1,5})\b")
TOTAL = re.compile(r"showing\s+[\d,.]+\s*-\s*[\d,.]+\s+of\s+([\d,.]+)\s+results", re.I)


def _suma(text: str) -> float:
    """„2,854.00” și „2.854,00” → 2854.0. Zecimale sunt doar 1–2 cifre după ultimul separator."""
    zecimale = re.search(r"[.,](\d{1,2})$", text)
    intreg = text[: zecimale.start()] if zecimale else text
    return float(re.sub(r"[.,]", "", intreg) + "." + (zecimale.group(1) if zecimale else "0"))


def citeste_produs(text: str, titlu: str, firimituri: list[str]) -> dict | None:
    """Datele unui produs din textul paginii; None dacă pagina nu e de produs."""
    cod = COD.search(text)
    if not cod:
        return None
    pret = PRET_LISTA.search(text)
    unitate = UNITATE.search(text)
    cale = [f.strip() for f in firimituri[1:-1] if f.strip()]  # fără „Home” și fără produs
    return {
        "cod": cod.group(1).rstrip(".").upper(),
        "denumire": titlu.strip(),
        "categorie": cale[0] if cale else "",
        "subcategorie": " / ".join(cale[1:]),
        "pret_lista_eur": _suma(pret.group(1)) if pret else None,
        "unitate": unitate.group(1).upper() if unitate else "",
    }


def total_rezultate(text: str) -> int | None:
    gasit = TOTAL.search(text)
    return int(re.sub(r"[.,]", "", gasit.group(1))) if gasit else None


def adresa_categorie(url: str) -> bool:
    return "/c/" in urlsplit(url).path


def adresa_produs(url: str) -> bool:
    """Forma din portal: …/Categorie/Subcategorie/Nume/p?productCode=19M410."""
    parti = urlsplit(url)
    return parti.path.endswith("/p") and "productCode=" in parti.query


def rand_din_lista(cod: str, denumire: str, adresa: str, poza: str) -> dict:
    """Un produs așa cum apare într-o listă. Categoriile vin din adresa lui."""
    cale = [unquote(p.replace("-", " ")) for p in urlsplit(adresa).path.split("/") if p]
    cale = cale[:-2]  # fără numele produsului și „p”
    return {
        "cod": cod.strip().upper(),
        "denumire": denumire.strip(),
        "categorie": cale[0] if cale else "",
        "subcategorie": " / ".join(cale[1:]),
        "adresa": adresa,
        "poza": poza,
    }


_SUMA = r"\d(?:[\d.,\xa0 ]*\d)?"
_MONEDA = r"(?:€|\$|&euro;|\bEUR\b|\bUSD\b)"

# Ordinea contează: întâi blocurile întregi, apoi sumele rămase în text și atribute.
_ASCUNDERI = [
    (re.compile(r"<(script|noscript|style)\b[^>]*>.*?</\1\s*>", re.I | re.S), ""),
    (re.compile(r"<(?:input|meta)\b[^>]*(?:hidden|csrf|token)[^>]*>", re.I), ""),
    (re.compile(rf"({_MONEDA}\s*){_SUMA}"), r"\g<1>0.00"),
    # Doar pe același rând și nu din mijlocul unui cod: „19M410” rămâne întreg.
    (re.compile(rf"(?<![A-Za-z0-9-]){_SUMA}((?:[ \t]|&nbsp;|\xa0)*{_MONEDA})"), r"0.00\g<1>"),
    (re.compile(r"""((?:price|value|discount|amount)[\w-]*["']?\s*[=:]\s*["']?)\d[\d.,]*""", re.I), r"\g<1>0"),
    (re.compile(r"\d+(?:[.,]\d+)?\s*%(?![0-9A-Fa-f]{2})"), "0%"),
    (re.compile(r"\d{1,3}(?:[.,]\d{3})*[.,]\d{2}(?!\d)"), "0.00"),
]


def ascunde_preturi(html: str) -> str:
    """Pagina salvată pentru calibrare: fără sume, scripturi și chei de sesiune."""
    for model, inlocuire in _ASCUNDERI:
        html = model.sub(inlocuire, html)
    return html
