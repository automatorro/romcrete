import { cache } from "react";

import { createClient } from "@/lib/supabase/server";

/**
 * Industriile, nevoile lor tipice și soluțiile Graco care le răspund.
 *
 * Vocabularul e comun tuturor organizațiilor și vine din Excelul „Baza clienți
 * Romcrete după CAEN”, prin migrații. Domeniul spune în ce unitate se socotește
 * o firmă; industria spune ce întrebi un brutar și ce întrebi o fabrică de mobilă.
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

export const getIndustries = cache(async (): Promise<Industry[]> => {
  const supabase = await createClient();
  const { data } = await supabase
    .from("industries")
    .select("id, label, domain_id, position")
    .order("label");
  return (data ?? []) as Industry[];
});

export const getSolutions = cache(async (): Promise<Solution[]> => {
  const supabase = await createClient();
  const { data } = await supabase
    .from("solutions")
    .select("id, label, what_it_does, benefit, availability, source_url")
    .order("position");
  return (data ?? []) as Solution[];
});

/** Nevoile unei industrii, în ordinea din Excel. */
export async function getNeeds(industryId: string): Promise<Need[]> {
  const supabase = await createClient();
  const { data } = await supabase
    .from("industry_needs")
    .select("id, industry_id, label, fluid, solution_id")
    .eq("industry_id", industryId)
    .order("position");
  return (data ?? []) as Need[];
}

/** Ce s-a hotărât în vizită despre fiecare nevoie. */
export async function getVisitNeeds(visitId: string): Promise<Record<string, NeedStatus>> {
  const supabase = await createClient();
  const { data } = await supabase.from("visit_needs").select("need_id, status").eq("visit_id", visitId);
  return Object.fromEntries((data ?? []).map((r) => [r.need_id as string, r.status as NeedStatus]));
}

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
