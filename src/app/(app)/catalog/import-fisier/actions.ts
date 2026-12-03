"use server";

import { revalidatePath } from "next/cache";

import { requireOrg } from "@/lib/auth";
import { planGraco, readSheets, toCatalogRow, type GracoItem } from "@/lib/graco-import";
import { createClient } from "@/lib/supabase/server";
import { allRows } from "@/lib/toate-randurile";

export type AddResult = { inserted: number; skipped: number; errors: string[] };

/**
 * Datele vin din browser, deci se curăță din nou: trec prin aceeași citire ca
 * rândurile unui tabel, cu aceleași limite.
 */
function clean(items: GracoItem[]): GracoItem[] {
  const text = (v: unknown) => (typeof v === "string" ? v : "");
  return items.slice(0, 50).flatMap((item) => {
    const [sheet] = readSheets([
      {
        name: "calup",
        rows: [
          ["cod", "denumire", "familie", "la ce foloseste", "adresa"],
          [text(item?.code), text(item?.name), text(item?.category), text(item?.description), text(item?.url)],
        ],
      },
    ]);
    return sheet.items;
  });
}

/** Adaugă un calup (cel mult 50). Doar adaugă; codurile care există deja se sar. */
export async function addGracoItems(items: GracoItem[]): Promise<AddResult> {
  const { orgId, organization, role } = await requireOrg();
  if (role === "agent") throw new Error("Importul catalogului îl face doar conducerea.");

  const supabase = await createClient();
  // Se recitesc la fiecare calup: o apăsare dublă sau o reîncercare nu dublează nimic.
  const existing = await allRows((from, to) =>
    supabase.from("catalog_items").select("sku").eq("org_id", orgId).order("id").range(from, to),
  );
  const batch = clean(items);
  const { fresh } = planGraco(batch, existing.map((e) => e.sku as string | null));
  const result: AddResult = { inserted: 0, skipped: batch.length - fresh.length, errors: [] };

  const vatRate = Number(organization.vat_rate) || 21;
  const rows = fresh.map((item) => toCatalogRow(item, orgId, vatRate));
  if (rows.length) {
    const { error } = await supabase.from("catalog_items").insert(rows);
    if (!error) result.inserted = rows.length;
    else {
      // O singură poziție cu probleme oprește tot calupul: intră una câte una.
      for (const row of rows) {
        const { error: one } = await supabase.from("catalog_items").insert(row);
        if (!one) result.inserted++;
        else if (one.code === "23505") result.skipped++;
        else result.errors.push(`${row.sku}: ${one.message}`);
      }
    }
  }

  revalidatePath("/catalog");
  return result;
}
