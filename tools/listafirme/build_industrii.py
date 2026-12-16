"""Regrupeaza baza pe industriile Graco (din "Industrii x Nevoi"), format lung: o firma apare o data per industrie.

Pentru fiecare industrie se iau cel mult TOP firmele cele mai specializate (cele mai putine coduri CAEN
autorizate), ca sa nu dispara industriile nise (unde prioritatea A globala ar lasa foarte putine firme).
Intrare: output/baza_toate.csv.gz (build_baza.py --doar-csv). Iesire: output/v2/
"""
import collections
import csv
import os
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_domenii import DOMENII, domeniu  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output", "v2")
os.makedirs(OUT, exist_ok=True)
TOP = 3000
PART = 16000

d = pd.read_csv(os.path.join(HERE, "output", "baza_toate.csv.gz"), dtype=str).fillna("")
d["n"] = d["Nr. coduri CAEN autorizate"].astype(int)

# industrie -> nevoi, solutii; industrie -> coduri
nev = collections.defaultdict(list)
for r in csv.reader(open(os.path.join(HERE, "nevoi_map.csv"), encoding="utf-8"), delimiter="|"):
    if r[0] != "industrie":
        nev[r[0]].append((r[1], r[2]))
ind_codes = collections.defaultdict(list)
for r in csv.reader(open(os.path.join(HERE, "caen_map.csv"), encoding="utf-8"), delimiter=";"):
    if r[0] == "cod_caen":
        continue
    for i in r[1:-1]:
        ind_codes[i.strip()].append(r[0])
dom_of = {}
nume_dom = {nr: nume for nr, nume, _ in DOMENII}
for i, cs in ind_codes.items():
    dom_of[i] = collections.Counter(domeniu(c) for c in cs).most_common(1)[0][0]

e = d.assign(Industrie=d["Industrii"].str.split("; ")).explode("Industrie")
e["Industrie"] = e["Industrie"].str.strip()
stat = []
parts_out = []
for i, g in e.groupby("Industrie"):
    g = g.sort_values(["n", "Judet", "Denumire"])
    take = g.head(TOP).copy()
    needs = nev.get(i, [])
    take.insert(0, "Industrie Graco", i)
    take.insert(1, "Nevoi (cum le spune clientul)", " | ".join(x[0] for x in needs))
    take.insert(2, "Solutii industrie", ", ".join(sorted({x[1] for x in needs})))
    parts_out.append((dom_of.get(i, "3.7"), take))
    stat.append({"Industrie Graco": i, "Sector (fisier)": f"{dom_of.get(i,'3.7')} {nume_dom[dom_of.get(i,'3.7')]}",
                 "Coduri CAEN": ", ".join(sorted(set(ind_codes[i]))),
                 "Firme active potrivite": len(g), "din care max 5 coduri (A)": int((g.n <= 5).sum()),
                 "Incluse in lista": len(take), "Nr nevoi": len(needs),
                 "Solutii": ", ".join(sorted({x[1] for x in needs}))})
pd.DataFrame(stat).sort_values(["Sector (fisier)", "Industrie Graco"]).to_csv(
    os.path.join(OUT, "3.0 Industrii Graco - rezumat.csv"), index=False, encoding="utf-8-sig")

cols_drop = ["Prioritate", "Industrii", "Solutii Graco"]
for dm in sorted({p[0] for p in parts_out}):
    x = pd.concat([p[1] for p in parts_out if p[0] == dm]).drop(columns=["Nr"] + [c for c in cols_drop if c in d.columns][:1])
    x.insert(0, "Nr", range(1, len(x) + 1))
    k = max(1, -(-len(x) // PART))
    for j in range(k):
        y = x.iloc[j * PART:(j + 1) * PART]
        nm = f"{dm} Baza clienti - {nume_dom[dm]}" + (f" (partea {j+1} din {k})" if k > 1 else "")
        with pd.ExcelWriter(os.path.join(OUT, nm + ".xlsx"), engine="openpyxl") as w:
            y.to_excel(w, sheet_name="Firme", index=False)
        print(nm, len(y))
print(len(stat), "industrii")
