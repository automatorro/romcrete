import type { Answers } from "./teren";

/** Întrebările care apar numai dacă service-ul are serviciul respectiv. */
const SERVICE_GROUPS: Record<string, string> = {
  fl_schimburi: "ulei", fl_livrare: "ulei", fl_evidenta: "ulei",
  fl_pierderi: "ulei", fl_tancuri: "ulei", fl_uzat: "ulei",
  gr_cum: "mecanica", gr_des: "mecanica",
  ab_cum: "adblue", ab_cant: "adblue",
  vp_pistoale: "vopsitorie", vp_cabina: "vopsitorie", vp_masini: "vopsitorie",
  ac_cum: "anticoroziv", ac_des: "anticoroziv",
};

const SELLABLE = ["ulei", "mecanica", "adblue", "vopsitorie", "anticoroziv"];

export const servicesOf = (a: Answers): string[] =>
  Array.isArray(a.fl_servicii) ? a.fl_servicii : [];

export const isGroupVisible = (groupId: string, a: Answers): boolean =>
  !SERVICE_GROUPS[groupId] || servicesOf(a).includes(SERVICE_GROUPS[groupId]);

/** A bifat servicii, dar niciunul pentru care avem ceva de vândut. */
export const nothingToSell = (a: Answers): boolean => {
  const services = servicesOf(a);
  return services.length > 0 && !services.some((s) => SELLABLE.includes(s));
};
