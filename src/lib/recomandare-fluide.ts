import { nothingToSell, servicesOf } from "./servicii-auto";
import type { Answers } from "./teren";

/**
 * Ce îi propui unui service auto, pe fiecare serviciu pe care îl are.
 * Pragurile sunt ipoteze, de corectat după primele vizite.
 */
export function recommendFluids(a: Answers): string[] {
  if (nothingToSell(a)) return ["Nu avem ce să-i vindem acum."];

  const out: string[] = [];
  const services = servicesOf(a);
  const is = (key: string, ...values: string[]) => values.includes(String(a[key] ?? ""));

  if (services.includes("ulei")) {
    const add = (text: string) => out.push(`Ulei: ${text}`);
    if (is("fl_pierderi", "banuieste", "nustiu")) add("întâi măsurați 30 de zile ulei cumpărat vs. facturat.");
    if (is("fl_livrare", "bidoane")) add("pompe pe butoi sau tamburi cu furtun.");
    if (is("fl_posturi", "p610", "p10p")) add("Pulse Pro, cu monitorizarea rezervoarelor.");
    else if (is("fl_posturi", "p12", "p35")) add("pornire cu contoare, pe un singur post.");
    if (is("fl_evidenta", "program")) add("integrarea cu programul lor merge la echipa tehnică.");
    if (is("fl_tancuri", "ochi")) add("monitorizarea nivelului în tancuri.");
    if (is("fl_uzat", "tavi")) add("colector mobil pentru uleiul uzat.");
  }
  if (services.includes("mecanica")) {
    if (is("gr_cum", "manuala")) out.push("Gresare: pompă pneumatică pe butoi.");
    else if (is("gr_cum", "pneumatica") && is("gr_des", "zilnic")) out.push("Gresare: instalație cu tambur.");
  }
  if (services.includes("adblue")) {
    if (is("ab_cum", "bidoane", "vrea")) out.push("AdBlue: pompă și contor.");
    else if (is("ab_cum", "butoi") && is("ab_cant", "mare")) out.push("AdBlue: instalație fixă cu contor.");
  }
  if (services.includes("vopsitorie")) {
    if (is("vp_pistoale", "cupa")) out.push("Vopsitorie: pistol HVLP sau air-assisted.");
    if (is("vp_cabina", "nu", "veche")) out.push("Vopsitorie: cabină de vopsit.");
  }
  if (services.includes("anticoroziv") && is("ac_cum", "cupa", "extern")) {
    out.push("Anticoroziv: pompă pe butoi cu pistol.");
  }
  if (services.length && is("fl_lucrari", "hala", "extindere", "renovare")) {
    out.push("De urmărit acum: instalațiile se pun odată cu lucrările din atelier.");
  }
  return out;
}
