import assert from "node:assert/strict";
import { test } from "node:test";

import { planGraco, readSheets, toCatalogRow } from "../src/lib/graco-import.ts";

const URL_HUB = "https://partnerportal.graco.com/Components/Pulse-HUB/p?productCode=25U972";

const pulse = {
  name: "Pulse",
  rows: [
    ["Rol", "La ce folosește", "Cod", "Denumire", "Adresa"],
    ["Comunicație", "Leagă wireless componentele.", "25U972", "Pulse® HUB", URL_HUB],
    ["Comunicație", "Leagă wireless componentele.", " 25u972 ", "Pulse® HUB", URL_HUB],
    ["Comunicație", "", "", "Fără cod", ""],
    ["", "", "", "", ""],
  ],
};
const produse = {
  name: "Produse",
  rows: [
    ["Domeniu", "Familie", "Cod", "Denumire", "Categorie", "Subcategorie", "Adresa", "Poza"],
    ["Industrie", "Pompe Husky cu dublă membrană", "0012", "Husky 1050", "Pumps", "A / B", "https://alt.site/x", ""],
  ],
};
const cautare = {
  name: "Căutare",
  rows: [
    ["in_listele_citite", "cod", "denumire", "categorie", "subcategorie", "adresa", "poza"],
    ["nu", "125M330", "Pulse Metered Dispense Valve", "Spray Guns", "Dispense / Metered Dispense Valves", "", ""],
  ],
};
const sumar = { name: "Ce putem vinde", rows: [["Domeniu", "Familie", "Exemple de coduri"], ["a", "b", "c"]] };

test("foaia Pulse: grupa e rolul, dublurile și rândurile fără cod nu intră", () => {
  const [sheet] = readSheets([pulse]);
  assert.equal(sheet.name, "Pulse");
  assert.deepEqual(sheet.items, [
    {
      code: "25U972",
      name: "Pulse® HUB",
      group: "Comunicație",
      category: "Pulse — Comunicație",
      description: "Leagă wireless componentele.",
      url: URL_HUB,
    },
  ]);
  assert.equal(sheet.skipped, 1);
});

test("foile Produse și Căutare; adresa din afara portalului se ignoră", () => {
  const [p, c] = readSheets([produse, cautare]);
  assert.equal(p.items[0].code, "0012");
  assert.equal(p.items[0].category, "Pompe Husky cu dublă membrană");
  assert.equal(p.items[0].url, null);
  assert.equal(p.items[0].description, null);
  assert.equal(c.items[0].group, "Metered Dispense Valves");
  assert.equal(c.items[0].category, "Metered Dispense Valves");
});

test("foile fără Cod și Denumire lipsesc", () => {
  assert.deepEqual(readSheets([sumar, { name: "gol", rows: [] }]), []);
});

test("codul existent se recunoaște indiferent de litere și spații", () => {
  const [sheet] = readSheets([pulse]);
  assert.equal(planGraco(sheet.items, [" 25u972", null]).fresh.length, 0);
  assert.equal(planGraco(sheet.items, [" 25u972"]).existing.length, 1);
  assert.equal(planGraco(sheet.items, ["ALT"]).fresh.length, 1);
});

test("poziția nouă: preț la cerere, activă, fără adresă de magazin", () => {
  const [sheet] = readSheets([pulse]);
  assert.deepEqual(toCatalogRow(sheet.items[0], "org", 21), {
    org_id: "org",
    sku: "25U972",
    name: "Pulse® HUB",
    category: "Pulse — Comunicație",
    description: "Leagă wireless componentele.",
    unit: "buc",
    unit_price: 0,
    vat_rate: 21,
    price_on_request: true,
    price_with_vat: null,
    shop_url: null,
    is_active: true,
    details: { sursa: "graco", adresa_portal: URL_HUB },
  });
});
