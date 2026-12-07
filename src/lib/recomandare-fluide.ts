import type { Answers } from "./teren";

/**
 * Ce e de făcut cu un service auto, din răspunsurile despre fluide.
 * Pragurile sunt ipoteze, de corectat după primele vizite.
 */
export function recommendFluids(a: Answers): string[] {
  const out: string[] = [];
  const posturi = String(a.fl_posturi ?? "");
  const dedicat = a.fl_program === "dedicat";

  if (a.fl_pierderi === "banuieste" || a.fl_pierderi === "nustiu") {
    out.push("Întâi măsurați 30 de zile: ulei cumpărat vs. ulei facturat.");
  }
  if (dedicat || posturi === "p610" || posturi === "p10p") {
    out.push("Propune Pulse Pro, cu monitorizarea rezervoarelor.");
  } else if (posturi === "p12" || posturi === "p35") {
    out.push("Propune pornirea cu contoare pe 1–2 uleiuri, pe un singur post.");
  }
  if (dedicat) out.push("Integrarea cu programul lor de service merge la echipa tehnică.");
  if (["hala", "extindere", "renovare"].includes(String(a.fl_lucrari ?? ""))) {
    out.push("De urmărit acum: traseele de fluide se pun odată cu lucrările din atelier.");
  }
  return out;
}
