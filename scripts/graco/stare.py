"""Progresul pe disc (o linie JSON pe produs) și fișierul Excel."""

import json
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook

# Pe Windows, ieșirea redirecționată e cp1252 și nu poate scrie „ș” sau „ț”.
for _flux in (sys.stdout, sys.stderr):
    if hasattr(_flux, "reconfigure"):
        _flux.reconfigure(encoding="utf-8", errors="replace")

COLOANE = [
    "cod", "denumire", "categorie", "subcategorie", "descriere",
    "pret_lista_eur", "unitate", "poza", "adresa", "citit_la",
]


def adauga(cale: Path, rand: dict) -> None:
    cale.parent.mkdir(parents=True, exist_ok=True)
    with cale.open("a+b") as f:
        # O oprire în timpul scrierii lasă o linie fără sfârșit; nu ne lipim de ea.
        if f.tell():
            f.seek(-1, 2)
            if f.read(1) != b"\n":
                f.write(b"\n")
        f.write(json.dumps(rand, ensure_ascii=False).encode("utf-8") + b"\n")


def incarca(cale: Path) -> dict[str, dict]:
    """Produsele citite până acum, după cod; ultima citire câștigă."""
    randuri: dict[str, dict] = {}
    if not cale.exists():
        return randuri
    for linie in cale.read_bytes().split(b"\n"):
        try:
            rand = json.loads(linie.decode("utf-8"))
            randuri[rand["cod"]] = rand
        except (ValueError, KeyError, TypeError):
            continue
    return randuri


def scrie_excel(randuri: list[dict], cale: Path) -> Path:
    """Întoarce fișierul scris efectiv (alt nume dacă cel cerut e deschis în Excel)."""
    carte = Workbook()
    foaie = carte.active
    foaie.title = "Produse Graco"
    foaie.append(COLOANE)
    for rand in randuri:
        foaie.append([rand.get(c) for c in COLOANE])
    text_ramane_text(foaie)
    foaie.freeze_panes = "B2"
    foaie.auto_filter.ref = foaie.dimensions
    for litera, latime in zip("ABCDEFGHIJ", (14, 60, 28, 40, 60, 14, 9, 40, 40, 18)):
        foaie.column_dimensions[litera].width = latime
    return salveaza(carte, cale)


def text_ramane_text(foaie) -> None:
    """Un text care începe cu „=” rămâne text, nu devine formulă."""
    for linie in foaie.iter_rows(min_row=2):
        for celula in linie:
            if isinstance(celula.value, str):
                celula.data_type = "s"


def salveaza(carte: Workbook, cale: Path) -> Path:
    cale.parent.mkdir(parents=True, exist_ok=True)
    try:
        carte.save(cale)
    except PermissionError:
        cale = cale.with_name(f"{cale.stem}-{datetime.now():%Y%m%d-%H%M%S}{cale.suffix}")
        carte.save(cale)
        print(f"Fișierul era deschis; am scris în {cale.name}.")
    return cale
