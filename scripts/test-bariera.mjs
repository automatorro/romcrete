import assert from "node:assert/strict";
import { test } from "node:test";

import { nextBarrier } from "../src/lib/bariera.ts";

const tot = { fl_pierderi: "stie", decide: "singur", cand: "acum", plata: "rate", angajament: "oferta" };
const id = (a, domain = "auto_fluide") => nextBarrier({ ...tot, ...a }, domain).id;

test("primul lucru care lipsește, în ordine", () => {
  assert.equal(nextBarrier({}, "auto_fluide").id, "problema");
  assert.equal(id({ decide: "influ" }), "decident");
  assert.equal(id({ cand: "l3p" }), "motiv");
  assert.equal(id({ plata: "nustie" }), "plata");
  assert.equal(id({ angajament: "cifre" }), "pas");
  assert.equal(id({}), "cere");
});

test("lucrările în atelier sunt un motiv de a cumpăra acum", () => {
  assert.equal(id({ cand: "nustiu", fl_lucrari: "renovare" }), "cere");
});

test("domeniile fără modul nu cer încă cifrele problemei", () => {
  assert.equal(nextBarrier({}, "constructii").id, "decident");
});

test("comanda confirmată închide lista", () => {
  assert.equal(nextBarrier({ angajament: "comanda" }, "auto_fluide").id, "comandat");
});
