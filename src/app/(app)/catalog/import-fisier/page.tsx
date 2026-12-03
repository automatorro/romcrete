import { redirect } from "next/navigation";

import { FileImport } from "@/app/(app)/catalog/import-fisier/file-import";
import { PageHeader } from "@/components/ui/page-header";
import { requireOrg } from "@/lib/auth";
import { createClient } from "@/lib/supabase/server";
import { allRows } from "@/lib/toate-randurile";

export const metadata = { title: "Import din fișier" };

export default async function FileImportPage() {
  const { orgId, role } = await requireOrg();
  if (role === "agent") redirect("/catalog");

  const supabase = await createClient();
  const existing = await allRows((from, to) =>
    supabase.from("catalog_items").select("sku").eq("org_id", orgId).order("id").range(from, to),
  );

  return (
    <div className="space-y-4">
      <PageHeader
        back={{ href: "/catalog", label: "Catalog" }}
        title="Import din fișier"
        description="Adaugă produse Graco dintr-un Excel. Intră doar codurile care lipsesc, cu preț la cerere. Pozițiile existente rămân neschimbate."
      />
      <FileImport existingSkus={existing.map((e) => e.sku as string | null)} />
    </div>
  );
}
