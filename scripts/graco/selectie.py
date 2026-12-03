"""Din tot ce s-a citit, un Excel cu „ce putem vinde” și cu produsele care merită păstrate.

Regula: rămâne ce poate cere un client de sine stătător; iese ce se cere doar ca să
completeze sau să repare un echipament. Nu șterge nimic: produse.jsonl rămâne întreg.

Descrierile familiilor sunt scrise de noi, pornind de la categorii și denumiri.
"""

import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from stare import incarca, salveaza, text_ramane_text

DATE = Path(__file__).resolve().parent / "date"
ACCESORII = "Components & Accessories"
PULSE = re.compile(r"\bpulse\b", re.I)  # nu și „Pulsation”

# Produse care doar dau un semnal în impulsuri: alt lucru decât sistemul Pulse.
IMPULSURI = re.compile(r"pulse[ -]?(output|count|counter|feedback|signal|width)|reed", re.I)

# Rolurile din sistemul Pulse; prima potrivire pe denumire câștigă.
ROLURI = [
    (r"software|fluid cards", "Programe și carduri", "Evidența consumului și legătura cu programul service-ului."),
    (r"dispense valve", "Pistoale de distribuție cu contor", "Măsoară uleiul sau antigelul dat la fiecare lucrare."),
    (r"oil bar", "Console și bare de distribuție", "Punct fix de distribuție în atelier."),
    (r"roll-around|asset kit|package", "Pachete cu pompă", "Ansamblu gata de folosit, cu pompă."),
    (r"tank|level|\bTLM\b|defender", "Rezervoare și nivel", "Urmăresc nivelul din rezervoare."),
    (r"\bhub\b|extender|antenna", "Comunicație", "Leagă wireless componentele de program."),
    (r"controller|starter kit|control", "Control la postul de lucru", "Comandă și autorizează distribuția."),
]

# Management și distribuție de fluide: se recunosc după denumire, oriunde le-ar pune portalul.
DUPA_NUME = [
    (re.compile(r"preset meter|dispense meter|metered dispense|[Mm]atrix"),
     ("Service auto și flote", "Contoare de distribuție ulei (preset, Matrix)",
      "Măsoară și limitează cantitatea de ulei dată la fiecare lucrare.", "Service-uri auto, reprezentanțe, flote")),
    (re.compile(r"pro ?dispense", re.I),
     ("Industrie și producție", "ProDispense: dozare controlată de fluide",
      "Module și panouri care comandă și măsoară distribuția.", "Producție, vopsitorii")),
]

# Familii: (fragment căutat în „categorie / subcategorie”, domeniu, familie, la ce folosește, cine ar cere).
# Prima potrivire câștigă. Fragmentele din „Components & Accessories” sunt și singurele care rămân de acolo.
DIN_ACCESORII = [
    ("Level Sensors", "Service auto și flote", "Senzori de nivel în rezervoare",
     "Urmăresc cât lichid mai e în rezervor.", "Service-uri, flote, depozite de lubrifianți"),
    ("Gear & Flow Meters", "Măsurare și control", "Debitmetre",
     "Măsoară cantitatea de fluid care trece.", "Service-uri, producție"),
    ("In Line Electronic Meters", "Măsurare și control", "Contoare electronice în linie",
     "Măsoară consumul pe traseu.", "Service-uri, producție"),
    ("Automation Software", "Măsurare și control", "Programe de automatizare",
     "Evidență și comandă pentru echipamente.", "Producție, service-uri"),
    ("Communication Devices", "Măsurare și control", "Comunicație și transmitere de date",
     "Leagă echipamentele la sistemul de evidență.", "Producție, service-uri"),
    ("Controllers & Accessories / Controllers", "Măsurare și control", "Controlere",
     "Comandă pompele și dozarea.", "Producție, integratori"),
    ("User Interfaces", "Măsurare și control", "Panouri de operare",
     "Afișaj și comandă pentru operator.", "Producție"),
    ("Divider Valves & Assemblies", "Ungere industrială", "Distribuitoare progresive pentru ungere centralizată",
     "Împart lubrifiantul la mai multe puncte.", "Utilaje, fabrici, cariere, agricultură"),
    ("Injectors & Accessories / Injectors", "Ungere industrială", "Injectoare de ungere",
     "Dozează lubrifiantul la fiecare punct.", "Utilaje, fabrici, flote"),
    ("Injector & Manifold Assemblies", "Ungere industrială", "Ansambluri de injectoare",
     "Grupuri de injectoare gata montate.", "Utilaje, fabrici, flote"),
    ("Box Lubricators", "Ungere industrială", "Ungătoare mecanice",
     "Ungere automată antrenată de utilaj.", "Industrie grea, compresoare"),
    ("Agitators & Components / Agitators", "Industrie și producție", "Agitatoare",
     "Țin materialul amestecat în butoi sau rezervor.", "Vopsitorii, chimie, producție"),
    ("Drum Elevators", "Industrie și producție", "Elevatoare pentru butoaie",
     "Ridică agitatorul sau pompa din butoi.", "Producție"),
    ("Pressure Pots", "Industrie și producție", "Recipiente sub presiune",
     "Alimentează pistolul cu material sub presiune.", "Vopsitorii, producție"),
    ("Tanks, Cups & Accessories / Hoppers", "Construcții și finisaje", "Cuve de alimentare",
     "Rezerva de material a pompei.", "Zugravi, firme de finisaje"),
    ("Fluid Heaters & Accessories / Fluid Heaters", "Industrie și producție", "Încălzitoare de fluid",
     "Aduc materialul la temperatura de aplicare.", "Vopsitorii, aplicatori de protecții"),
    ("Air Compressors", "Industrie și producție", "Compresoare", "Sursă de aer.", "Ateliere"),
    ("Air Drying", "Industrie și producție", "Uscătoare de aer", "Scot umezeala din aer.", "Vopsitorii"),
    ("Grinding Vacuum", "Construcții și finisaje", "Aspiratoare pentru șlefuire și frezare beton",
     "Colectează praful de beton.", "Firme de pardoseli și construcții"),
]

RESTUL = [
    ("Hose Reels", "Service auto și flote", "Tamburi cu furtun",
     "Furtun de ulei, aer sau apă strâns pe tambur.", "Service-uri, ateliere, spălătorii"),
    ("Cord & Light Reels", "Service auto și flote", "Tamburi cu cablu și lampă",
     "Curent și lumină la postul de lucru.", "Service-uri, ateliere"),
    ("Metering Systems", "Industrie și producție", "Sisteme de dozare cu măsurare",
     "Dozează cantități controlate de material.", "Producție, asamblare"),
    ("Dispensing Systems", "Industrie și producție", "Sisteme de distribuție și aplicare",
     "Aplică adezivi, etanșanți și alte fluide.", "Producție, asamblare"),
    ("Proportioning Systems", "Industrie și producție", "Sisteme bicomponente",
     "Amestecă în raport fix două materiale și le aplică.", "Izolații cu spumă, protecții anticorozive"),
    ("Supply Systems", "Industrie și producție", "Sisteme de alimentare din butoi",
     "Scot materiale vâscoase din butoi și le trimit în linie.", "Producție, asamblare"),
    ("Drum & Pail Unloaders", "Industrie și producție", "Descărcătoare de butoaie și găleți",
     "Golesc recipientele cu materiale groase.", "Alimentară, cosmetice, chimie"),
    ("Bin Evacuation", "Industrie și producție", "Golire de containere mari",
     "Scot produsul din containere mari.", "Alimentară, cosmetice"),
    ("Airless Sprayers", "Construcții și finisaje", "Pompe airless (inclusiv air-assisted)",
     "Vopsire, glet, protecții.", "Zugravi, constructori, vopsitorii"),
    ("Air Powered Sprayers", "Industrie și producție", "Pachete de pulverizare pneumatice",
     "Vopsire și acoperiri cu aer comprimat.", "Ateliere, vopsitorii"),
    ("Line Stripers", "Marcaj rutier", "Mașini de marcaj",
     "Trasează linii pe drumuri, parcări, terenuri.", "Firme de drumuri, primării, administratori de parcări"),
    ("Traffic Tape", "Marcaj rutier", "Aplicatoare de bandă rutieră",
     "Lipesc banda de marcaj.", "Firme de drumuri"),
    ("Pressure Washers", "Curățare", "Spălătoare cu presiune", "Spălare industrială.", "Ateliere, flote, fabrici"),
    ("Abrasive Blast", "Construcții și finisaje", "Sablare", "Pregătirea suprafețelor.", "Protecții anticorozive"),
    ("Concrete Scarifiers", "Construcții și finisaje", "Freze de beton",
     "Pregătirea pardoselilor.", "Firme de pardoseli"),
    ("Fluid Reclamation", "Service auto și flote", "Recuperare de fluide uzate",
     "Colectează uleiul și lichidele scoase.", "Service-uri, flote"),
    ("Fluid & Flow Control", "Măsurare și control", "Control de fluid și debit",
     "Reglează trecerea fluidului.", "Producție"),
    ("Diaphragm Pumps", "Industrie și producție", "Alte pompe cu dublă membrană",
     "Transfer de chimicale, uleiuri, ape cu impurități.", "Chimie, alimentară, tratare ape, service-uri"),
    ("Piston Pumps", "Industrie și producție", "Pompe cu piston",
     "Transfer și alimentare, inclusiv materiale vâscoase.", "Producție, service-uri, vopsitorii"),
    ("Plunger Pumps", "Industrie și producție", "Pompe cu plonjor", "Debite la presiune mare.", "Producție"),
    ("Gear Pumps", "Industrie și producție", "Pompe cu roți dințate", "Dozare constantă.", "Producție"),
    ("Hand Pumps", "Service auto și flote", "Pompe manuale",
     "Transfer din butoi fără aer sau curent.", "Service-uri, agricultură"),
    ("Centrifugal Pumps", "Industrie și producție", "Pompe centrifugale", "Debit mare.", "Producție, alimentară"),
    ("Bellow Pumps", "Industrie și producție", "Pompe cu burduf",
     "Transfer de chimicale sensibile.", "Chimie, electronică"),
    ("Progressive Cavity", "Industrie și producție", "Pompe cu șurub excentric",
     "Materiale groase, curgere lină.", "Alimentară, producție"),
]

PISTOALE = ("Construcții și finisaje", "Pistoale, aplicatoare și dozatoare",
            "Aplicare manuală sau automată.", "Zugravi, vopsitorii, service-uri, producție")


def _cale(produs: dict) -> str:
    return f"{produs.get('categorie', '')} / {produs.get('subcategorie', '')}"


def _potrivire(produs: dict, reguli: list[tuple]) -> tuple | None:
    cale = _cale(produs)
    for fragment, *rest in reguli:
        # Fragmentul se potrivește pe segmente întregi la capăt: „Hoppers” nu prinde și accesoriile cuvelor.
        if (cale.endswith(fragment) if produs.get("categorie") == ACCESORII else fragment in cale):
            return tuple(rest)
    return None


def _regula_accesorii(produs: dict) -> tuple | None:
    gasit = _potrivire(produs, DIN_ACCESORII)
    if gasit:
        return gasit
    # Aceste ramuri se păstrează cu tot cu sub-ramurile lor.
    for ramura in ("Communication Devices", "Grinding Vacuum"):
        if ramura in produs.get("subcategorie", ""):
            return next(tuple(r[1:]) for r in DIN_ACCESORII if r[0] == ramura)
    return None


def sistem_pulse(produs: dict) -> bool:
    nume = produs.get("denumire", "").replace("(R)", "")
    return bool(PULSE.search(nume)) and not IMPULSURI.search(nume)


def rol_pulse(produs: dict) -> tuple[str, str]:
    nume = produs.get("denumire", "")
    return next(((rol, folos) for model, rol, folos in ROLURI if re.search(model, nume, re.I)), ("Altele", ""))


def _dupa_nume(produs: dict) -> tuple | None:
    return next((f for model, f in DUPA_NUME if model.search(produs.get("denumire", ""))), None)


def tine(produs: dict) -> bool:
    if sistem_pulse(produs) or _dupa_nume(produs):
        return True
    categorie = produs.get("categorie", "")
    if categorie == ACCESORII:
        return _regula_accesorii(produs) is not None
    if categorie.startswith("Spray Guns"):
        ultima = produs.get("subcategorie", "")
        return not re.search(r"accessor|\btips\b|\bparts\b|nozzle|needle|air caps|component", ultima, re.I)
    return True


def familie(produs: dict) -> tuple[str, str, str, str]:
    """(domeniu, familie, la ce folosește, cine ar cere)."""
    categorie = produs.get("categorie", "")
    if sistem_pulse(produs):
        return ("Service auto și flote", "Pulse: gestionarea uleiului și a fluidelor",
                "Evidența consumului de ulei și a nivelului din rezervoare, cu echipamente conectate.",
                "Service-uri auto, reprezentanțe, flote")
    if _dupa_nume(produs):
        return _dupa_nume(produs)
    if "Diaphragm Pumps" in produs.get("subcategorie", "") and re.search("husky", produs.get("denumire", ""), re.I):
        return ("Industrie și producție", "Pompe Husky cu dublă membrană",
                "Transfer de chimicale, uleiuri, antigel, ape cu impurități.",
                "Service-uri, chimie, alimentară, tratare ape")
    if categorie == ACCESORII:
        gasit = _regula_accesorii(produs)
    else:
        gasit = _potrivire(produs, RESTUL)
        if not gasit and categorie.startswith("Spray Guns"):
            gasit = PISTOALE
    return gasit or ("De încadrat", produs.get("subcategorie") or categorie, "", "")


def _foaie(foaie, antet: list[str], randuri: list[list], latimi: list[int]) -> None:
    foaie.append(antet)
    for rand in randuri:
        foaie.append(rand)
    text_ramane_text(foaie)
    for celula in foaie[1]:
        celula.font = Font(bold=True)
    for i, latime in enumerate(latimi):
        foaie.column_dimensions[chr(ord("A") + i)].width = latime
    foaie.freeze_panes = "A2"
    foaie.auto_filter.ref = foaie.dimensions


def scrie(produse: list[dict], cale: Path) -> Path:
    pastrate = sorted(
        ((familie(p), p) for p in produse if tine(p)),
        key=lambda x: (x[0][0] == "De încadrat", x[0][0], x[0][1], x[1].get("denumire", ""), x[1]["cod"]),
    )
    familii: dict[tuple, list[dict]] = {}
    for f, p in pastrate:
        familii.setdefault(f, []).append(p)

    sumar = []
    for (domeniu, nume, folos, cine), lista in familii.items():
        # Exemple cu denumiri diferite, nu trei variante ale aceluiași model.
        exemple = list({p.get("denumire", ""): p for p in lista}.values())[:3]
        sumar.append([domeniu, nume, folos, cine, len(lista),
                      "\n".join(f"{p['cod']}: {p.get('denumire', '')}" for p in exemple)])

    carte = Workbook()
    pulse = sorted(
        ([*rol_pulse(p), p["cod"], p.get("denumire"), p.get("adresa")] for p in produse if sistem_pulse(p)),
        key=lambda r: (r[0] == "Altele", r[0], r[3]),
    )
    if pulse:
        foaie = carte.active
        foaie.title = "Pulse"
        _foaie(foaie, ["Rol", "La ce folosește", "Cod", "Denumire", "Adresa"], pulse, [36, 55, 14, 95, 50])
        prima = carte.create_sheet("Ce putem vinde")
    else:
        prima = carte.active
        prima.title = "Ce putem vinde"
    _foaie(prima, ["Domeniu", "Familie", "La ce folosește", "Cine ar cere", "Câte", "Exemple de coduri"],
           sumar, [24, 40, 55, 40, 8, 90])
    for linie in prima.iter_rows(min_row=2):
        for celula in linie:
            celula.alignment = Alignment(wrap_text=True, vertical="top")

    _foaie(carte.create_sheet("Produse"),
           ["Domeniu", "Familie", "Cod", "Denumire", "Categorie", "Subcategorie", "Adresa", "Poza"],
           [[f[0], f[1], p["cod"], p.get("denumire"), p.get("categorie"), p.get("subcategorie"),
             p.get("adresa"), p.get("poza")] for f, p in pastrate],
           [24, 40, 14, 70, 28, 55, 40, 40])
    return salveaza(carte, cale)


def main() -> int:
    # Listele citite, plus ce au găsit în plus căutările.
    toate = incarca(DATE / "produse.jsonl")
    for cautare in sorted(DATE.glob("cautare-*.jsonl")):
        toate.update(incarca(cautare))
    produse = list(toate.values())
    if not produse:
        print("Nu există date. Rulează întâi: python extrage.py liste")
        return 1
    cale = scrie(produse, DATE / "ce-putem-vinde.xlsx")
    print(f"{sum(map(tine, produse))} din {len(produse)} produse păstrate, în {cale}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
