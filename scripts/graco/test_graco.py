import tempfile
import unittest
from pathlib import Path
from unittest import mock

from openpyxl import Workbook, load_workbook

from parsare import adresa_categorie, adresa_produs, ascunde_preturi, citeste_produs, rand_din_lista, total_rezultate
from stare import COLOANE, adauga, incarca, scrie_excel

TEXT = """0.9 M (3 ft) Insulated Heated Hose
Product number 19M410
Graco heated hoses are designed to give accurate temperature.
€1,712.40 EUR / EA
List price  €2,854.00 EUR | Discount 40.0%
Pricing is subject to change."""

CALE = [
    "Home",
    "Components & Accessories",
    "Hose, Pipe, Tubing & Accessories",
    "Hoses",
    "0.9 M (3 ft) Insulated Heated Hose",
]


class Parsare(unittest.TestCase):
    def test_produs(self):
        p = citeste_produs(TEXT, CALE[-1], CALE)
        self.assertEqual(p["cod"], "19M410")
        self.assertEqual(p["denumire"], CALE[-1])
        self.assertEqual(p["pret_lista_eur"], 2854.00)
        self.assertEqual(p["unitate"], "EA")
        self.assertEqual(p["categorie"], "Components & Accessories")
        self.assertEqual(p["subcategorie"], "Hose, Pipe, Tubing & Accessories / Hoses")
        self.assertNotIn(1712.40, p.values())

    def test_fara_pret_de_lista(self):
        p = citeste_produs("Product number 19M410\n€1,712.40 EUR / EA", "X", CALE)
        self.assertIsNone(p["pret_lista_eur"])

    def test_pagina_de_login(self):
        self.assertIsNone(citeste_produs("Sign in\nPassword", "Login", []))

    def test_total(self):
        self.assertEqual(total_rezultate("SHOWING 1-20 OF 4696 RESULTS"), 4696)
        self.assertIsNone(total_rezultate("nimic"))

    def test_adrese(self):
        self.assertTrue(adresa_categorie("https://partnerportal.graco.com/Components/c/Components"))
        self.assertFalse(adresa_categorie("https://partnerportal.graco.com/cart"))
        self.assertTrue(adresa_produs("https://partnerportal.graco.com/A/B/Hose/p?productCode=19M410"))
        self.assertFalse(adresa_produs("https://partnerportal.graco.com/Components/c/Components"))

    def test_rand_din_lista(self):
        adresa = "https://partnerportal.graco.com/Components-%26-Accessories/Hose%2C-Pipe/Hoses/Heated-Hose/p?productCode=19M410"
        r = rand_din_lista("19m410", " Heated Hose ", adresa, "https://partnerportal.graco.com/medias/a.jpg")
        self.assertEqual(r["cod"], "19M410")
        self.assertEqual(r["denumire"], "Heated Hose")
        self.assertEqual(r["categorie"], "Components & Accessories")
        self.assertEqual(r["subcategorie"], "Hose, Pipe / Hoses")
        self.assertEqual(r["adresa"], adresa)
        self.assertEqual(r["poza"], "https://partnerportal.graco.com/medias/a.jpg")
        self.assertNotIn("pret_lista_eur", r)

    def test_ascunde_preturi(self):
        html = (
            '<b>€1,712.40 EUR</b> <i>2.854,00 €</i> Discount 40.0% '
            '<span data-price="1712.4">x</span> {"value":1712.4,"formattedValue":"€1,712.40"} '
            'Product number 19M410'
        )
        out = ascunde_preturi(html)
        for secret in ("1,712", "1712", "2.854", "40.0"):
            self.assertNotIn(secret, out)
        self.assertIn("19M410", out)

    def test_sondajul_nu_pastreaza_scripturi_si_chei_de_sesiune(self):
        html = (
            '<script>var p={"net":1712}</script>'
            '<input type="hidden" name="CSRFToken" value="abc-secret">'
            '<meta name="_csrf" content="xyz-secret">'
            '<div data-price="1712">€ 1712</div><h1>Hose</h1>'
        )
        out = ascunde_preturi(html)
        for secret in ("1712", "abc-secret", "xyz-secret"):
            self.assertNotIn(secret, out)
        self.assertIn("<h1>Hose</h1>", out)

    def test_ascunderea_nu_strica_codul_de_dinaintea_pretului(self):
        out = ascunde_preturi("Product number 19M410\n\n€1,712.40 EUR\nCode 24F853 € 12")
        self.assertIn("19M410", out)
        self.assertIn("24F853", out)
        self.assertNotIn("1,712", out)


class Stare(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.progres = self.dir / "date" / "produse.jsonl"

    def test_dubluri(self):
        adauga(self.progres, {"cod": "A1", "denumire": "vechi"})
        adauga(self.progres, {"cod": "A1", "denumire": "nou"})
        self.assertEqual(incarca(self.progres), {"A1": {"cod": "A1", "denumire": "nou"}})

    def test_linie_stricata(self):
        adauga(self.progres, {"cod": "A1"})
        with self.progres.open("a", encoding="utf-8") as f:
            f.write('{"cod": "A')
        self.assertEqual(list(incarca(self.progres)), ["A1"])
        # Următorul produs nu se lipește de linia ruptă.
        adauga(self.progres, {"cod": "B2"})
        self.assertEqual(list(incarca(self.progres)), ["A1", "B2"])

    def test_fara_progres(self):
        self.assertEqual(incarca(self.progres), {})

    def test_excel(self):
        cale = scrie_excel([{"cod": "0012", "denumire": "=1+1", "pret_lista_eur": 2854.0}], self.dir / "g.xlsx")
        foaie = load_workbook(cale).active
        self.assertEqual([c.value for c in foaie[1]], COLOANE)
        self.assertEqual(foaie["A2"].value, "0012")
        self.assertEqual(foaie["B2"].value, "=1+1")
        self.assertEqual(foaie["B2"].data_type, "s")
        self.assertEqual(foaie["F2"].value, 2854.0)

    def test_excel_deschis(self):
        cerut = self.dir / "g.xlsx"
        real = Workbook.save

        def ocupat(carte, cale):
            if Path(cale) == cerut:
                raise PermissionError
            real(carte, cale)

        with mock.patch.object(Workbook, "save", ocupat):
            cale = scrie_excel([{"cod": "A1"}], cerut)
        self.assertNotEqual(cale, cerut)
        self.assertTrue(cale.exists())


if __name__ == "__main__":
    unittest.main()
