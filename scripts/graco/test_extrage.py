"""Comenzile cu browser, pe un portal fals servit local. Nimic nu iese în rețea."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from playwright.sync_api import sync_playwright

import extrage

B = extrage.BAZA
CAT = f"{B}/Components-%26-Accessories/c/Components-%26-Accessories"
SUB = f"{B}/Components-%26-Accessories/Hose%2C-Pipe/c/Hoses"
PRODUS = f"{B}/Components-%26-Accessories/Hoses/Heated-Hose/p/19M410"
LOGIN = "<form><input type='password'></form>"
PAGINI = {
    f"{B}/": f"<a href='{CAT}'>Components</a><a href='{SUB}'>Hoses</a><a href='{B}/cart'>Cart</a>",
    CAT: f"<p>SHOWING 1-1 OF 1 RESULTS</p><a href='{PRODUS}'>Heated Hose</a><a href='{SUB}'>Hoses</a>",
    PRODUS: "<h1>Heated Hose</h1><p>Product number 19M410</p><p>€1,712.40 EUR / EA</p>"
            "<p>List price €2,854.00 EUR | Discount 40.0%</p>",
}


class FaraBrowser(unittest.TestCase):
    def test_categorii_txt(self):
        self.assertEqual(extrage.citeste_categorii("# x\nhttps://a/c/1\tPompe\n\n"), [("https://a/c/1", "Pompe")])

    def test_nume_categorie(self):
        self.assertEqual(extrage.nume_categorie(SUB), "Components & Accessories / Hose, Pipe")


class CuBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.raspunsuri = {}  # adresa → [(status, html), …] folosite pe rând
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)
        self.page.route("**/*", self.serveste)
        self.addCleanup(mock.patch.stopall)
        mock.patch.object(extrage, "PAUZA", 0).start()

    def serveste(self, route):
        url = route.request.url
        rand = self.raspunsuri.get(url)
        status, html = rand.pop(0) if rand else (200, PAGINI.get(url, ""))
        route.fulfill(status=status, content_type="text/html; charset=utf-8", body=html)

    def test_blocaj(self):
        self.raspunsuri[CAT] = [(429, "Too many requests")]
        with self.assertRaises(extrage.Blocat):
            extrage.mergi(self.page, CAT)

    def test_captcha(self):
        self.raspunsuri[CAT] = [(200, "<div class='g-recaptcha' style='width:300px;height:80px'>x</div>")]
        with self.assertRaises(extrage.Blocat):
            extrage.mergi(self.page, CAT)

    def test_sesiune_expirata(self):
        self.raspunsuri[PRODUS] = [(200, LOGIN)]
        with mock.patch("builtins.input", return_value="") as intrebare:
            extrage.mergi(self.page, PRODUS)
        intrebare.assert_called_once()
        self.assertIn("19M410", self.page.inner_text("body"))

    def test_alt_site(self):
        with self.assertRaises(ValueError):
            extrage.mergi(self.page, "https://example.com/")

    def test_sondaj_fara_preturi(self):
        extrage.sondaj(self.page, CAT, None, self.dir)
        salvat = {f.name: f.read_text(encoding="utf-8") for f in (self.dir / "sondaj").iterdir()}
        self.assertIn("19M410", salvat["produs.html"])
        self.assertIn("19M410", salvat["produs.txt"])
        self.assertIn(PRODUS, salvat["categorie-legaturi.txt"])
        for nume, continut in salvat.items():
            for secret in ("1,712", "2,854", "40.0"):
                self.assertNotIn(secret, continut, nume)

    def test_categorii_nu_suprascrie(self):
        extrage.mergi(self.page, f"{B}/")
        prima = extrage.categorii(self.page, self.dir)
        self.assertEqual([u for u, _ in extrage.citeste_categorii(prima.read_text(encoding="utf-8"))], [CAT, SUB])
        prima.write_text("# editat de mine\n", encoding="utf-8")
        extrage.mergi(self.page, f"{B}/")
        a_doua = extrage.categorii(self.page, self.dir)
        self.assertNotEqual(a_doua, prima)
        self.assertEqual(prima.read_text(encoding="utf-8"), "# editat de mine\n")


if __name__ == "__main__":
    unittest.main()
