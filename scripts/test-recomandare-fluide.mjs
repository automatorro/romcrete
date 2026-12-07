import assert from "node:assert/strict";
import { register } from "node:module";
import { test } from "node:test";

// Node nu completează singur extensia „.ts” la importurile din cod.
register(
  "data:text/javascript," +
    encodeURIComponent(
      "export const resolve = (s, c, next) => next(/^\\.\\.?\\//.test(s) && !/\\.\\w+$/.test(s) ? s + '.ts' : s, c);",
    ),
);
const { recommendFluids } = await import("../src/lib/recomandare-fluide.ts");
const { isGroupVisible } = await import("../src/lib/servicii-auto.ts");

const text = (a) => recommendFluids(a).join(" | ");

test("fără servicii bifate nu recomandă nimic", () => {
  assert.deepEqual(recommendFluids({}), []);
});

test("doar servicii fără produse", () => {
  assert.deepEqual(recommendFluids({ fl_servicii: ["itp", "electrica"] }), ["Nu avem ce să-i vindem acum."]);
});

test("întrebările apar numai pentru serviciile bifate", () => {
  assert.equal(isGroupVisible("vp_cabina", { fl_servicii: ["ulei"] }), false);
  assert.equal(isGroupVisible("fl_tancuri", { fl_servicii: ["ulei"] }), true);
  assert.equal(isGroupVisible("fl_posturi", {}), true);
});

test("recomandă numai pe serviciile bifate", () => {
  const a = { fl_servicii: ["adblue"], ab_cum: "bidoane", vp_cabina: "nu", fl_pierderi: "nustiu" };
  assert.equal(text(a), "AdBlue: pompă și contor.");
});

test("ulei: mărimea atelierului alege soluția", () => {
  assert.match(text({ fl_servicii: ["ulei"], fl_posturi: "p610" }), /Pulse Pro/);
  assert.match(text({ fl_servicii: ["ulei"], fl_posturi: "p35" }), /un singur post/);
  assert.match(text({ fl_servicii: ["ulei"], fl_tancuri: "ochi" }), /tancuri/);
});

test("fiecare serviciu vandabil are propunerea lui", () => {
  const a = {
    fl_servicii: ["mecanica", "vopsitorie", "anticoroziv"],
    gr_cum: "manuala", vp_pistoale: "cupa", ac_cum: "extern",
  };
  assert.match(text(a), /Gresare.*Vopsitorie.*Anticoroziv/);
});
