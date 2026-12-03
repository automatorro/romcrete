import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

import selectie


def produs(cod, categorie, subcategorie, denumire="Produs"):
    return {"cod": cod, "categorie": categorie, "subcategorie": subcategorie, "denumire": denumire}


A = "Components & Accessories"
PULSE = produs("25V711", A, "Automation & Control Equipment / Controllers & Accessories / Controller Accessories",
               "A universal controller for Pulse Asset")
SENZOR = produs("S1", A, "Automation & Control Equipment / Meters, Gauges & Sensors / Level Sensors")
SURUB = produs("F1", A, "Fasteners / Bolts & Screws / Screws")
FITING = produs("F2", A, "Fittings / Elbows", "Pulsation elbow")
ACCESORIU_CONTOR = produs("F3", A, "Automation & Control Equipment / Meters, Gauges & Sensors / Meter, Gauge & Sensor Accessories")
POMPA = produs("P1", "Pumps & Packages", "Pumps / Displacement Pumps / Reciprocating Pumps / Diaphragm Pumps")
AIRLESS = produs("E1", "Complete Units & Packages", "Spray Packages / Airless Sprayers")
PISTOL = produs("G1", "Spray Guns, Applicators & Dispense Devices", "Spray Guns / Airless Guns")
DUZA = produs("G2", "Spray Guns, Applicators & Dispense Devices", "Spray & Dispense Accessories / Spray Tips & Modules")
NOU = produs("N1", "Complete Units & Packages", "Ceva Nou / Necunoscut")


class Selectie(unittest.TestCase):
    def test_ce_poate_cere_un_client_ramane(self):
        for p in (PULSE, SENZOR, POMPA, AIRLESS, PISTOL, NOU):
            self.assertTrue(selectie.tine(p), p["cod"])

    def test_piesele_si_accesoriile_ies(self):
        for p in (SURUB, FITING, ACCESORIU_CONTOR, DUZA):
            self.assertFalse(selectie.tine(p), p["cod"])

    def test_pulse_are_familia_lui_in_service_auto(self):
        domeniu, familie, *_ = selectie.familie(PULSE)
        self.assertEqual(domeniu, "Service auto și flote")
        self.assertIn("Pulse", familie)

    def test_necunoscutul_nu_dispare(self):
        domeniu, familie, *_ = selectie.familie(NOU)
        self.assertEqual(domeniu, "De încadrat")
        self.assertEqual(familie, "Ceva Nou / Necunoscut")

    def test_contoarele_de_ulei_nu_sunt_accesorii(self):
        sub = "Spray & Dispense Accessories / Metering & Dispensing Accessories & Kits"
        for nume in (
            "60 litre preset meter - includes nozzle/extension kit",
            "Matrix Electronic Dispense Meter, 14 gpm or Less",
            "Matrix™ Metered Dispense Valve for Oil Applications",
        ):
            p = produs("M1", A, sub, nume)
            self.assertTrue(selectie.tine(p), nume)
            self.assertEqual(selectie.familie(p)[0], "Service auto și flote")
            self.assertIn("Contoare de distribuție", selectie.familie(p)[1])
        self.assertFalse(selectie.tine(produs("M2", A, sub, "Nozzle extension")))

    def test_prodispense_ramane(self):
        p = produs("26A129", A, "Spray & Dispense Accessories / Fluid Control Modules", "ProDispense Fluid Panel Kit, Oil Meter")
        self.assertTrue(selectie.tine(p))
        self.assertIn("ProDispense", selectie.familie(p)[1])

    def test_husky_se_vede_dupa_nume(self):
        husky = produs("H1", "Pumps & Packages", POMPA["subcategorie"], "Husky 1050 Air Diaphragm Pump")
        self.assertIn("Husky", selectie.familie(husky)[1])
        self.assertIn("dublă membrană", selectie.familie(husky)[1])
        self.assertNotIn("Husky", selectie.familie(POMPA)[1])
        self.assertIn("dublă membrană", selectie.familie(POMPA)[1])

    def test_semnalul_de_impulsuri_nu_e_sistemul_pulse(self):
        for nume in ("IM35 Stainless In Line Meter with Pulse Output", "Husky 1050 with Pulse Count",
                     "Pulse Counter Kit", "Pulsation Dampener"):
            self.assertFalse(selectie.sistem_pulse(produs("x", A, "y", nume)), nume)
        for nume in ("Pulse® HUB", "Graco® Pulse® Fluid Defender®", "Pulse(R) Level Ultrasonic Cellular Tank Monitor"):
            self.assertTrue(selectie.sistem_pulse(produs("x", A, "y", nume)), nume)

    def test_rolurile_pulse(self):
        cazuri = {
            "Pulse software with a Keyloop software interface": "Programe și carduri",
            "Pulse Mobile Hub Kit with Remote Antenna": "Comunicație",
            "Pulse® Extender (EU) - Wall Mount": "Comunicație",
            "Pulse Metered Dispense Valve for Oil Applications": "Pistoale de distribuție cu contor",
            "Pulse Mobile Metered Dispense Valve for Oil": "Pistoale de distribuție cu contor",
            "Pulse® Oil Bar Console": "Console și bare de distribuție",
            "Pulse Tank Level Monitor Pressure (TLM) Kit - 1.0 bar": "Rezervoare și nivel",
            "Pulse® Roll-Around Package - Meter with Rigid Extension": "Pachete cu pompă",
            "Universal Pulse Asset kit with a 5:1 pump": "Pachete cu pompă",
            "A universal controller for Pulse Pro": "Control la postul de lucru",
            "Pulse® Pump Air Control - NPT": "Control la postul de lucru",
        }
        for nume, rol in cazuri.items():
            self.assertEqual(selectie.rol_pulse(produs("x", A, "y", nume))[0], rol, nume)

    def test_foaia_pulse(self):
        hub = produs("25U972", A, "Controller Accessories", "Pulse® HUB")
        with tempfile.TemporaryDirectory() as tmp:
            carte = load_workbook(selectie.scrie([hub, POMPA], Path(tmp) / "s.xlsx"))
            self.assertEqual(carte.sheetnames[0], "Pulse")
            randuri = list(carte["Pulse"].iter_rows(min_row=2, values_only=True))
            self.assertEqual([(r[0], r[2]) for r in randuri], [("Comunicație", "25U972")])
            carte.close()

    def test_excel_cu_doua_foi(self):
        with tempfile.TemporaryDirectory() as tmp:
            cale = selectie.scrie([PULSE, SURUB, POMPA], Path(tmp) / "s.xlsx")
            carte = load_workbook(cale)
            self.assertEqual(carte.sheetnames, ["Pulse", "Ce putem vinde", "Produse"])
            coduri = [r[2] for r in carte["Produse"].iter_rows(min_row=2, values_only=True)]
            self.assertEqual(sorted(coduri), ["25V711", "P1"])
            familii = list(carte["Ce putem vinde"].iter_rows(min_row=2, values_only=True))
            self.assertEqual(sum(r[4] for r in familii), 2)
            self.assertTrue(any("25V711" in r[5] for r in familii))
            carte.close()


if __name__ == "__main__":
    unittest.main()
