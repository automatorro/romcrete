import type { Answers } from "./teren";

/**
 * Ce îl mai desparte de cumpărare: primul lucru care lipsește și ce are agentul
 * de făcut. Contează ce a făcut clientul, nu cât de interesat pare.
 */
export const BARRIERS = {
  problema: { label: "Problema nu are cifre", action: "Propune măsurarea de 30 de zile." },
  decident: { label: "Lipsește decidentul", action: "Cere o întâlnire cu patronul sau cu cine decide." },
  motiv: { label: "Fără motiv să cumpere acum", action: "Află ce l-ar grăbi și revino atunci." },
  plata: { label: "Nu știe cum plătește", action: "Discută rate sau leasing." },
  pas: { label: "N-a acceptat un pas concret", action: "Propune demonstrația, cu dată." },
  cere: { label: "De cerut comanda", action: "Cere comanda." },
  comandat: { label: "Comandă confirmată", action: "Urmărește livrarea și punerea în funcțiune." },
} as const;

export type BarrierId = keyof typeof BARRIERS;

export function nextBarrier(a: Answers, domainId: string | null) {
  const is = (key: string, ...values: string[]) => values.includes(String(a[key] ?? ""));
  const id: BarrierId = is("angajament", "comanda")
    ? "comandat"
    : // Doar domeniile cu modul propriu au întrebarea despre cifrele problemei.
      domainId === "auto_fluide" && !is("fl_pierderi", "stie")
      ? "problema"
      : !is("decide", "singur")
        ? "decident"
        : !is("cand", "acum", "l13") && !is("fl_lucrari", "hala", "extindere", "renovare")
          ? "motiv"
          : !is("plata", "cash", "rate", "fonduri")
            ? "plata"
            : !is("angajament", "demo", "oferta")
              ? "pas"
              : "cere";
  return { id, ...BARRIERS[id] };
}
