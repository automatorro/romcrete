import assert from "node:assert/strict";
import { test } from "node:test";

import { recommendFluids } from "../src/lib/recomandare-fluide.ts";

test("fără răspunsuri nu recomandă nimic", () => {
  assert.deepEqual(recommendFluids({}), []);
});

test("pierdere bănuită sau necunoscută cere întâi măsurarea", () => {
  for (const fl_pierderi of ["banuieste", "nustiu"]) {
    assert.match(recommendFluids({ fl_pierderi })[0], /30 de zile/);
  }
  assert.deepEqual(recommendFluids({ fl_pierderi: "stie" }), []);
});

test("atelier mic pornește cu contoare pe un post", () => {
  for (const fl_posturi of ["p12", "p35"]) {
    assert.match(recommendFluids({ fl_posturi }).join(" "), /un singur post/);
  }
});

test("peste 5 posturi propune Pulse Pro", () => {
  for (const fl_posturi of ["p610", "p10p"]) {
    assert.match(recommendFluids({ fl_posturi }).join(" "), /Pulse Pro/);
  }
});

test("programul dedicat bate mărimea atelierului și cere echipa tehnică", () => {
  const text = recommendFluids({ fl_posturi: "p12", fl_program: "dedicat" }).join(" ");
  assert.match(text, /Pulse Pro/);
  assert.match(text, /echipa tehnică/);
  assert.doesNotMatch(text, /un singur post/);
});

test("lucrările planificate fac firma de urmărit acum", () => {
  for (const fl_lucrari of ["hala", "extindere", "renovare"]) {
    assert.match(recommendFluids({ fl_lucrari }).join(" "), /acum/);
  }
  assert.deepEqual(recommendFluids({ fl_lucrari: "nimic" }), []);
});
