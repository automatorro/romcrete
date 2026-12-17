import { cache } from "react";

import { createClient } from "@/lib/supabase/server";

/**
 * Industriile, nevoile lor tipice și soluțiile Graco care le răspund.
 *
 * Vocabularul e comun tuturor organizațiilor și vine din Excelul „Baza clienți
 * Romcrete după CAEN”, prin migrații. Domeniul spune în ce unitate se socotește
 * o firmă; industria spune ce întrebi un brutar și ce întrebi o fabrică de mobilă.
 */

import type { Industry, Need, NeedStatus, Solution } from "@/lib/industrii-tipuri";

export * from "@/lib/industrii-tipuri";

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
