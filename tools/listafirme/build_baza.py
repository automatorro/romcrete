"""Construieste "3.Baza clienti" din datele deschise ONRC (data.gov.ro).

Intrari (in folderul data/):
  od_firme.csv, od_caen_autorizat.csv, od_stare_firma.csv, od_reprezentanti_legali.csv,
  n_caen.csv (nomenclator), coresp.xlsx (corespondenta CAEN Rev.2 -> Rev.3, ONRC)
  caen_map.csv (cod CAEN Rev.3 -> industrii -> solutii Graco, din tabul "2.Coduri CAEN")

Utilizare:
  python build_baza.py                 # toate codurile din caen_map.csv
  python build_baza.py --caen 9531     # pilot pe un cod
"""
import argparse
import collections
import csv
import os
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "output")
ACTIV = "1048"  # "functiune" in n_stare_firma.csv


def rows(name):
    with open(os.path.join(DATA, name), encoding="utf-8", errors="replace") as f:
        next(f)
        for line in f:
            yield line.rstrip("\r\n").split("^")


def load_caen_map(only):
    m = {}
    with open(os.path.join(HERE, "caen_map.csv"), encoding="utf-8") as f:
        for r in csv.reader(f, delimiter=";"):
            if r[0] == "cod_caen":
                continue
            # industriile contin si ele ";" -> ultima coloana = solutii, restul = industrii
            cod, sol = r[0].zfill(4), r[-1].strip()
            ind = "; ".join(x.strip() for x in r[1:-1])
            if not only or cod in only:
                m[cod] = (ind, sol)
    return m


def load_rev2_to_rev3():
    d = pd.read_excel(os.path.join(DATA, "coresp.xlsx"), header=None, dtype=str, skiprows=6)
    d = d[[0, 2]].copy()
    d[0] = d[0].ffill()
    d = d.dropna()
    m = collections.defaultdict(set)
    for a, b in zip(d[0], d[2]):
        a, b = a.strip().zfill(4), b.strip().rstrip("*").strip().zfill(4)
        if a.isdigit() and b.isdigit():
            m[a].add(b)
    return m


def load_den_rev3():
    den = {}
    for p in rows("n_caen.csv"):
        if len(p) >= 7 and p[6] == "3" and p[4]:
            den[p[4].zfill(4)] = p[5]
    return den


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--caen", nargs="*", default=None)
    ap.add_argument("--doar-csv", action="store_true", help="scrie doar output/baza_toate.csv.gz (rapid)")
    ap.add_argument("--fara-pf", action="store_true", help="exclude PF/II/IF")
    a = ap.parse_args()
    only = {c.zfill(4) for c in a.caen} if a.caen else None
    cmap = load_caen_map(only)
    targets = set(cmap)
    r2 = load_rev2_to_rev3()
    den3 = load_den_rev3()
    print(f"Coduri tinta: {len(targets)}")

    # 1. firme active (doar stare "functiune")
    st = collections.defaultdict(set)
    for p in rows("od_stare_firma.csv"):
        if len(p) > 1:
            st[p[0]].add(p[1])
    active = {k for k, v in st.items() if v == {ACTIV}}
    del st
    print(f"Firme active: {len(active)}")

    # 2. coduri autorizate
    rev3 = collections.defaultdict(set)
    old = collections.defaultdict(set)
    total = collections.Counter()
    for p in rows("od_caen_autorizat.csv"):
        if len(p) < 3 or p[0] not in active:
            continue
        reg, cod, ver = p[0], p[1].zfill(4), p[2]
        total[reg] += 1
        if ver == "3":
            rev3[reg].add(cod)
        elif ver == "2":
            old[reg].add(cod)
    match = {}
    for reg in set(rev3) | set(old):
        if rev3.get(reg):  # firma a trecut deja pe Rev.3 -> folosim doar Rev.3
            m, src = rev3[reg] & targets, "Rev.3"
        else:
            conv = set().union(*(r2.get(c, set()) for c in old[reg])) if old[reg] else set()
            m, src = conv & targets, "convertit din Rev.2"
        if m:
            match[reg] = (sorted(m), src)
    del rev3, old
    print(f"Firme active potrivite: {len(match)}")

    # 3. reprezentanti legali (doar nume + calitate)
    rep = collections.defaultdict(list)
    for p in rows("od_reprezentanti_legali.csv"):
        if len(p) > 3 and p[0] in match and p[1]:
            rep[p[0]].append(f"{p[1].strip()} ({p[3].strip() or '-'})")

    # 4. date firma
    out = []
    for p in rows("od_firme.csv"):
        if len(p) < 20 or p[2] not in match:
            continue
        reg = p[2]
        forma = p[5]
        if a.fara_pf and forma in ("PF", "II", "IF"):
            continue
        coduri, src = match[reg]
        adresa = ", ".join(x for x in [p[9] + (" nr. " + p[10] if p[10] else ""),
                                       ("bl. " + p[11]) if p[11] else "", ("sc. " + p[12]) if p[12] else "",
                                       ("et. " + p[13]) if p[13] else "", ("ap. " + p[14]) if p[14] else "",
                                       p[17]] if x and x.strip())
        ind = sorted({i.strip() for c in coduri for i in cmap[c][0].split(";") if i.strip()})
        sol = sorted({s.strip() for c in coduri for s in cmap[c][1].split(",") if s.strip()})
        n_tot = total.get(reg, 0)
        out.append({
            "CUI": p[1] if p[1] != "0" else "",
            "Denumire": p[0],
            "Forma juridica": forma,
            "Judet": p[7],
            "Localitate": p[8],
            "Adresa": adresa,
            "Cod postal": p[15].strip(),
            "Web": p[18],
            "Nr. inmatriculare": reg,
            "Data inmatriculare": p[3],
            "CAEN potrivite (Rev.3)": ", ".join(coduri),
            "Denumire CAEN": " | ".join(den3.get(c, "") for c in coduri),
            "Sursa CAEN": src,
            "Nr. coduri CAEN autorizate": n_tot,
            "Focus (% coduri potrivite)": round(100 * len(coduri) / n_tot) if n_tot else "",
            "Industrii": "; ".join(ind),
            "Solutii Graco": ", ".join(sol),
            "Reprezentanti legali": "; ".join(rep.get(reg, [])[:5]),
            "Asociati / actionari": "",
            "Telefon": "",
            "Email": "",
            "Status pipeline": "",
            "Responsabil": "",
            "Ultim contact": "",
            "Urmatorul contact": "",
            "Note": "",
        })
    df = pd.DataFrame(out)
    # ONRC nu publica activitatea principala: prioritizam firmele cu putine coduri autorizate (mai specializate)
    n = df["Nr. coduri CAEN autorizate"]
    df.insert(0, "Prioritate", ["A" if x <= 5 else "B" if x <= 20 else "C" for x in n])
    df = df.sort_values(["Prioritate", "Judet", "Denumire"])
    df.insert(0, "Nr", range(1, len(df) + 1))
    os.makedirs(OUT, exist_ok=True)
    tag = "_".join(sorted(targets)) if only else "toate"
    df.to_csv(os.path.join(OUT, f"baza_{tag}.csv.gz"), index=False)
    if a.doar_csv:
        print("CSV scris", len(df))
        return
    path = os.path.join(OUT, f"3.Baza clienti_{tag}.xlsx")
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        df.to_excel(w, sheet_name="3.Baza clienti", index=False)
        pj = df.groupby("Judet").size().sort_values(ascending=False).rename("Nr firme").reset_index()
        pj.to_excel(w, sheet_name="3.1 Pe judete", index=False)
        pc = (df.assign(c=df["CAEN potrivite (Rev.3)"].str.split(", ")).explode("c")
              .groupby("c").size().rename("Nr firme").reset_index().rename(columns={"c": "CAEN"}))
        pc.to_excel(w, sheet_name="3.2 Pe coduri CAEN", index=False)
    print(f"Scris: {path}  ({len(df)} firme)")
    print(df["Forma juridica"].value_counts().head(8).to_string())
    print(df["Sursa CAEN"].value_counts().to_string())
    print(pj.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
