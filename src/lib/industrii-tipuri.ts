/**
 * Partea din industrii care nu atinge baza de date: tipurile, etichetele și
 * recomandarea. Stă separat ca să poată intra în componentele din browser, fără
 * să tragă după ea clientul Supabase de server.
 */

export type Availability = "da" | "partial" | "nu";

export type Solution = {
  id: string;
  label: string;
  what_it_does: string | null;
  benefit: string | null;
  availability: Availability;
  source_url: string | null;
};

export type Industry = {
  id: string;
  label: string;
  domain_id: string | null;
  position: number;
};

export type Need = {
  id: string;
  industry_id: string;
  /** Continuarea lui „Vrem să…”, așa cum o spune clientul. */
  label: string;
  fluid: string | null;
  solution_id: string;
};

/** „da” = confirmată în vizită, „nu” = infirmată. Fără intrare = nediscutată. */
export type NeedStatus = "da" | "nu";

export const AVAILABILITY_LABELS: Record<Availability, string> = {
  da: "O vindem",
  partial: "O vindem în parte",
  nu: "Nu o vindem încă",
};

/**
 * Soluțiile care răspund nevoilor confirmate, fiecare o dată, cu nevoile care
 * au dus la ea. Cele pe care Romcrete nu le vinde se arată separat: sunt cerere
 * neacoperită, nu ofertă.
 */
export function recommendSolutions(
  needs: Need[],
  statuses: Record<string, NeedStatus>,
  solutions: Solution[],
): { solution: Solution; needs: Need[] }[] {
  const byId = new Map(solutions.map((s) => [s.id, s]));
  const grouped = new Map<string, Need[]>();
  for (const need of needs) {
    if (statuses[need.id] !== "da") continue;
    grouped.set(need.solution_id, [...(grouped.get(need.solution_id) ?? []), need]);
  }
  return [...grouped.entries()]
    .map(([id, list]) => ({ solution: byId.get(id), needs: list }))
    .filter((r): r is { solution: Solution; needs: Need[] } => Boolean(r.solution));
}
