"""Imparte baza completa pe domenii (doar prioritate A), un fisier numerotat 3.x pe domeniu."""
import os
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")

DOMENII = [  # (nr, nume, diviziuni CAEN)
    ("3.1", "Agricultura si silvicultura", range(1, 4)),
    ("3.2", "Extractie, energie, apa si deseuri", list(range(5, 10)) + list(range(35, 40))),
    ("3.3", "Industrie alimentara si bauturi", range(10, 12)),
    ("3.4", "Industrie prelucratoare", range(12, 34)),
    ("3.5", "Constructii", range(41, 44)),
    ("3.6", "Comert si transport", range(45, 54)),
    ("3.7", "Servicii, administratie, sanatate, auto service", range(54, 100)),
]


def domeniu(coduri):
    div = int(str(coduri).split(",")[0].strip()[:2])
    for nr, nume, r in DOMENII:
        if div in r:
            return nr
    return "3.7"


def main():
    src = os.path.join(OUT, "3.Baza clienti_toate.xlsx")
    d = pd.read_excel(src, sheet_name="3.Baza clienti", dtype={"CUI": str, "Cod postal": str, "CAEN potrivite (Rev.3)": str})
    d = d[d["Prioritate"] == "A"].copy()
    d["Domeniu"] = d["CAEN potrivite (Rev.3)"].map(domeniu)
    rez = []
    for nr, nume, _ in DOMENII:
        x = d[d["Domeniu"] == nr].drop(columns=["Domeniu"]).copy()
        x["Nr"] = range(1, len(x) + 1)
        path = os.path.join(OUT, f"{nr} Baza clienti - {nume}.xlsx")
        with pd.ExcelWriter(path, engine="openpyxl") as w:
            x.to_excel(w, sheet_name="Firme", index=False)
            x.groupby("Judet").size().sort_values(ascending=False).rename("Nr firme").reset_index() \
                .to_excel(w, sheet_name="Pe judete", index=False)
            (x.assign(c=x["CAEN potrivite (Rev.3)"].str.split(", ")).explode("c").groupby("c").size()
             .rename("Nr firme").reset_index().rename(columns={"c": "CAEN"})
             .to_excel(w, sheet_name="Pe coduri CAEN", index=False))
        rez.append((nr, nume, len(x), os.path.getsize(path)))
        print(nr, nume, len(x), round(os.path.getsize(path) / 1e6, 1), "MB")
    pd.DataFrame(rez, columns=["Nr", "Domeniu", "Firme", "Bytes"]).to_csv(os.path.join(OUT, "rezumat_domenii.csv"), index=False)


if __name__ == "__main__":
    main()
