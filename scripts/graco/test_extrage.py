"""Comenzile cu browser, pe un portal fals servit local. Nimic nu iese în rețea."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

import extrage

B = extrage.BAZA
CAT = f"{B}/Components-%26-Accessories/c/Components-%26-Accessories"
SUB = f"{B}/Components-%26-Accessories/Hose%2C-Pipe/c/Hoses"
PRODUS = f"{B}/Components-%26-Accessories/Hoses/Heated-Hose/p?productCode=19M410"
LOGIN = "<form><input type='password'></form>"
PAGINI = {
    f"{B}/": f"<a href='{CAT}'>Components</a><a href='{SUB}'>Hoses</a><a href='{B}/cart'>Cart</a>",
    CAT: f"<p>SHOWING 1-1 OF 1 RESULTS</p><a href='{PRODUS}'>Heated Hose</a><a href='{SUB}'>Hoses</a>",
    PRODUS: "<h1>Heated Hose</h1><p>Product number 19M410</p><p>€1,712.40 EUR / EA</p>"
            "<p>List price €2,854.00 EUR | Discount 40.0%</p>",
}


def lista(total, *coduri):
    """O pagină de listă cu aceeași structură ca portalul."""
    carduri = "".join(
        f"<div class='product-item'><a class='thumb' href='/Components-%26-Accessories/Hoses/H{c}/p?productCode={c}'"
        f" data-product-code='{c}'><img src='/medias/{c}.jpg'></a>"
        f"<a class='name' href='/Components-%26-Accessories/Hoses/H{c}/p?productCode={c}'> Produs {c} </a></div>"
        for c in coduri
    )
    return f"<div id='product-grid' data-total-results-size='{total}'>{carduri}</div>"


def pagina_lista(n):
    return f"{CAT}?q=%3Aname-asc&page={n}&pageSize={extrage.PE_PAGINA}"


def pagina_cautare(q, text, n):
    """Forma din legăturile de paginare ale portalului; cu alta, întoarce mereu prima pagină."""
    return f"{B}/search?q={q}%3Arelevance&text={text}&sort=relevance&pageSize={extrage.PE_PAGINA}&page={n}"


class FaraBrowser(unittest.TestCase):
    def test_categoriile_fara_produse_se_sar(self):
        toate = [(f"{B}/c/root", ""), (f"{B}/Brochures/c/Node-494", "Brochures"), (CAT, "C")]
        self.assertEqual(extrage.categorii_de_citit(toate), [(CAT, "C")])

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

    def test_prima_pagina_lenta_nu_inchide_scriptul(self):
        self.page.unroute("**/*")
        self.page.route("**/*", lambda route: route.abort("timedout"))
        with mock.patch("builtins.print") as afisat:
            extrage.prima_pagina(self.page)
        self.assertIn(B, str(afisat.call_args_list))

    def test_redirectionare_in_timpul_navigarii(self):
        self.raspunsuri[CAT] = [(200, "<script>location.replace('/')</script>")]
        extrage.mergi(self.page, CAT)
        self.assertEqual(self.page.url, CAT)
        self.assertIn("SHOWING", self.page.inner_text("body"))

    def test_navigare_intrerupta(self):
        from playwright.sync_api import Error

        real = self.page.goto
        incercari = []

        def intrerupta(url, **kw):
            incercari.append(url)
            if len(incercari) == 1:
                raise Error(f'Page.goto: Navigation to "{url}" is interrupted by another navigation to "{B}/"')
            return real(url, **kw)

        with mock.patch.object(self.page, "goto", intrerupta):
            extrage.mergi(self.page, CAT)
        self.assertEqual(self.page.url, CAT)

    def test_trimis_mereu_pe_prima_pagina(self):
        self.raspunsuri[CAT] = [(200, "<script>location.replace('/')</script>")] * 5
        with self.assertRaises(RuntimeError):
            extrage.mergi(self.page, CAT)

    def test_eroarea_nu_inchide_fereastra(self):
        incercari = []

        def actiune():
            incercari.append(1)
            if len(incercari) == 1:
                raise RuntimeError("ceva trecător")

        with mock.patch("builtins.input", return_value=""):
            self.assertTrue(extrage.ruleaza(self.page, actiune))
        self.assertEqual(len(incercari), 2)

    def test_renuntare_dupa_eroare(self):
        def actiune():
            raise RuntimeError("mereu")

        with mock.patch("builtins.input", return_value="q"):
            self.assertFalse(extrage.ruleaza(self.page, actiune))

    def test_blocajul_nu_se_reincearca(self):
        incercari = []

        def actiune():
            incercari.append(1)
            raise extrage.Blocat("429")

        with mock.patch("builtins.input", return_value=""):
            self.assertFalse(extrage.ruleaza(self.page, actiune))
        self.assertEqual(len(incercari), 1)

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

    def pregateste_liste(self):
        (self.dir / "categorii.txt").write_text(f"{CAT}\tComponents\n", encoding="utf-8")
        PAGINI_LISTA = {pagina_lista(0): lista(3, "A1", "B2"), pagina_lista(1): lista(3, "C3")}
        mock.patch.dict(PAGINI, PAGINI_LISTA).start()

    def test_liste_toate_paginile(self):
        self.pregateste_liste()
        extrage.liste(self.page, self.dir)
        randuri = extrage.incarca(self.dir / "produse.jsonl")
        self.assertEqual(sorted(randuri), ["A1", "B2", "C3"])
        self.assertEqual(randuri["C3"]["denumire"], "Produs C3")
        self.assertEqual(randuri["C3"]["poza"], f"{B}/medias/C3.jpg")
        self.assertTrue((self.dir / "graco.xlsx").exists())
        self.assertFalse((self.dir / "erori.txt").exists())

    def test_liste_nu_reciteste_categoria_terminata(self):
        self.pregateste_liste()
        extrage.liste(self.page, self.dir)
        with mock.patch.object(extrage, "mergi", side_effect=AssertionError("n-ar trebui")):
            extrage.liste(self.page, self.dir)

    def test_liste_noteaza_ce_lipseste(self):
        (self.dir / "categorii.txt").write_text(f"{CAT}\tComponents\n", encoding="utf-8")
        mock.patch.dict(PAGINI, {pagina_lista(0): lista(5, "A1")}).start()
        extrage.liste(self.page, self.dir)
        self.assertIn("1 din 5", (self.dir / "erori.txt").read_text(encoding="utf-8"))

    def test_liste_pagina_fara_grila_opreste(self):
        (self.dir / "categorii.txt").write_text(f"{CAT}\tComponents\n", encoding="utf-8")
        mock.patch.dict(PAGINI, {pagina_lista(0): "<p>altceva</p>"}).start()
        with self.assertRaises(RuntimeError):
            extrage.liste(self.page, self.dir)
        self.assertFalse((self.dir / "categorii-gata.txt").exists())

    def test_cautare_arata_ce_nu_aveam(self):
        extrage.adauga(self.dir / "produse.jsonl", {"cod": "A1"})
        adresa = lambda n: pagina_cautare("Pulse+Pro", "Pulse+Pro", n)
        mock.patch.dict(PAGINI, {adresa(0): lista(2, "A1"), adresa(1): lista(2, "Z9")}).start()
        cale = extrage.cauta(self.page, "Pulse Pro", self.dir)
        self.assertEqual(cale.name, "cautare-pulse-pro.xlsx")
        carte = load_workbook(cale)
        randuri = list(carte.active.iter_rows(min_row=2, values_only=True))
        self.assertEqual({r[1]: r[0] for r in randuri}, {"A1": "da", "Z9": "nu"})
        # Căutarea nu se amestecă în datele din liste.
        self.assertEqual(list(extrage.incarca(self.dir / "produse.jsonl")), ["A1"])

    def test_cautare_cu_structura_reala_a_portalului(self):
        # În căutare grila nu are id și nici totalul ca atribut, doar scris în pagină.
        def rezultate(*coduri):
            carduri = lista(0, *coduri).split(">", 1)[1].rsplit("</div>", 1)[0]
            return f"<p>Showing 1-1 of 2 results</p><ul class='product__listing product__grid'>{carduri}</ul>"

        adresa = lambda n: pagina_cautare("Pulse", "Pulse", n)
        mock.patch.dict(PAGINI, {adresa(0): rezultate("A1"), adresa(1): rezultate("B2")}).start()
        cale = extrage.cauta(self.page, "Pulse", self.dir)
        coduri = [r[1] for r in load_workbook(cale).active.iter_rows(min_row=2, values_only=True)]
        self.assertEqual(sorted(coduri), ["A1", "B2"])
        self.assertFalse((self.dir / "erori.txt").exists())

    def test_cautare_cu_alta_pagina_o_salveaza_pentru_calibrare(self):
        adresa = pagina_cautare("Pulse", "Pulse", 0)
        mock.patch.dict(PAGINI, {adresa: "<p>altfel de pagină, €1,712.40</p>"}).start()
        with self.assertRaises(RuntimeError):
            extrage.cauta(self.page, "Pulse", self.dir)
        salvat = (self.dir / "sondaj" / "cautare.html").read_text(encoding="utf-8")
        self.assertNotIn("1,712", salvat)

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
