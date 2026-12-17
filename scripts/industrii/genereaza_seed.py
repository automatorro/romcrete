#!/usr/bin/env python3
"""Generează migrarea cu datele din Excelul „Baza clienți Romcrete după CAEN".

Citește foile „Soluții Graco" și „Industrii x Nevoi" și scrie un fișier SQL cu
soluțiile, industriile și nevoile lor. Rulează la nevoie, când Excelul se
corectează; migrarea rezultată se aplică după cea de schemă.

    python3 scripts/industrii/genereaza_seed.py baza.xlsx supabase/migrations/<timestamp>_industrii_date.sql
"""
import re
import sys
import unicodedata

import openpyxl

# Domeniul aplicației care i se potrivește industriei. Doar acolo unde potrivirea e
# limpede: restul rămân fără domeniu până se hotărăște dacă merită un domeniu nou
# (un domeniu cere intervale de producție, întrebări și categorii de catalog).
DOMAIN_BY_SOLUTION = {
    "S01": "constructii", "S03": "constructii", "S04": "constructii", "S06": "constructii",
    "S11": "constructii", "S32": "constructii", "S36": "constructii",
    "S10": "industrial", "S13": "industrial", "S14": "industrial", "S15": "industrial",
    "S09": "ignifugare",
    "S07": "izolatii",
    "S12": "marcaje",
    "S02": "lemn",
    "S05": "injectari", "S08": "injectari",
    "S29": "auto_fluide", "S30": "auto_fluide", "S31": "auto_fluide",
}
DOMAIN_OVERRIDE = {
    "Service-uri caroserie": "auto_fluide",
    "Firme de constructii (utilaje)": "constructii",
}
AVAILABILITY = {"da": "da", "partial": "partial", "nu": "nu"}


def slug(text: str) -> str:
    text = unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def q(value) -> str:
    if value is None or str(value).strip() in ("", "-"):
        return "null"
    return "'" + str(value).strip().replace("'", "''") + "'"


def codes(value) -> list[str]:
    return [c for c in re.findall(r"\d{4}", str(value or ""))]


def array(items: list[str]) -> str:
    return "array[" + ", ".join(q(i) for i in items) + "]::text[]" if items else "'{}'::text[]"


def main(src: str, out: str) -> None:
    wb = openpyxl.load_workbook(src, read_only=True, data_only=False)

    solutions = []
    for i, r in enumerate(list(wb["Solutii Graco"].iter_rows(values_only=True))[1:]):
        if not r[0] or not str(r[0]).startswith("S"):
            continue
        availability = AVAILABILITY[str(r[4]).strip().lower()]
        solutions.append((str(r[0]).strip(), r[1], r[2], r[3], availability, r[5], r[6], i + 1))
    known = {s[0] for s in solutions}

    industries: dict[str, dict] = {}
    needs = []
    for r in list(wb["Industrii x Nevoi"].iter_rows(values_only=True))[1:]:
        label, need, sol = r[1], r[4], str(r[6] or "").strip()
        if not label or not need:
            continue
        # Persoanele fizice (vopsit acasă) nu sunt ținta B2B: soluția rămâne în catalog, industria nu.
        if not codes(r[2]) and not codes(r[3]):
            continue
        if sol not in known:
            raise SystemExit(f"Soluție necunoscută {sol!r} la {label!r}")
        label = " ".join(str(label).split())
        ind = industries.setdefault(
            slug(label),
            {"label": label, "main": [], "secondary": [], "domain": None, "pos": len(industries) + 1},
        )
        for c in codes(r[2]):
            if c not in ind["main"]:
                ind["main"].append(c)
        for c in codes(r[3]):
            if c not in ind["secondary"] and c not in ind["main"]:
                ind["secondary"].append(c)
        if ind["domain"] is None:
            ind["domain"] = DOMAIN_OVERRIDE.get(label) or DOMAIN_BY_SOLUTION.get(sol)
        needs.append((slug(label), " ".join(str(need).split()), r[5], sol, r[9], r[10]))

    lines = [
        "-- Datele din Excelul „Baza clienți Romcrete după CAEN”: soluții, industrii, nevoi.",
        "-- Generat de scripts/industrii/genereaza_seed.py; nu se editează de mână.",
        "",
        "insert into public.solutions",
        "  (id, label, what_it_does, example_models, availability, benefit, source_url, position)",
        "values",
    ]
    lines.append(",\n".join(
        f"  ({q(s[0])}, {q(s[1])}, {q(s[2])}, {q(s[3])}, {q(s[4])}, {q(s[5])}, {q(s[6])}, {s[7]})"
        for s in solutions
    ) + ";")
    lines += [
        "",
        "insert into public.industries (id, label, domain_id, caen_main, caen_secondary, position)",
        "values",
    ]
    lines.append(",\n".join(
        f"  ({q(k)}, {q(v['label'])}, {q(v['domain'])}, {array(v['main'])}, {array(v['secondary'])}, {v['pos']})"
        for k, v in industries.items()
    ) + ";")
    lines += [
        "",
        "insert into public.industry_needs (id, industry_id, label, fluid, solution_id, source_url, note, position)",
        "values",
    ]
    lines.append(",\n".join(
        f"  ('N{i + 1:03d}', {q(n[0])}, {q(n[1])}, {q(n[2])}, {q(n[3])}, {q(n[4])}, {q(n[5])}, {i + 1})"
        for i, n in enumerate(needs)
    ) + ";")

    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{len(solutions)} soluții, {len(industries)} industrii, {len(needs)} nevoi")
    print("fără domeniu:", sum(1 for v in industries.values() if not v["domain"]))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
