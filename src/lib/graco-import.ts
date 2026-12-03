/**
 * Importul produselor Graco dintr-un Excel: ce rânduri se pot aduce, care există
 * deja în catalog și cum arată o poziție nouă.
 *
 * Fără importuri: rulează în browser, pe server și în `node --test`.
 * Importul doar adaugă. Prețurile din fișier nu se citesc: pozițiile intră „la cerere”.
 */

export type GracoItem = {
  code: string;
  name: string;
  /** După ce se bifează în ecran: rolul Pulse, familia sau subcategoria. */
  group: string;
  category: string;
  description: string | null;
  /** Pagina din Graco Partner Portal. */
  url: string | null;
};

export type GracoSheet = {
  name: string;
  items: GracoItem[];
  /** Rânduri fără cod sau fără denumire. */
  skipped: number;
};

export const MAX_IMPORT = 500;

const PORTAL = "https://partnerportal.graco.com/";

export const skuKey = (sku: string | null | undefined) => (sku ?? "").trim().toUpperCase();

const plain = (value: string) =>
  value.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();

/** Foile care au coloanele „Cod” și „Denumire” pe primul rând. */
export function readSheets(sheets: { name: string; rows: string[][] }[]): GracoSheet[] {
  const out: GracoSheet[] = [];
  for (const sheet of sheets) {
    const header = (sheet.rows[0] ?? []).map((cell) => plain(cell ?? ""));
    const col = (name: string) => header.indexOf(name);
    if (col("cod") < 0 || col("denumire") < 0) continue;

    const items: GracoItem[] = [];
    const seen = new Set<string>();
    let skipped = 0;
    for (const row of sheet.rows.slice(1)) {
      const at = (name: string) => (col(name) < 0 ? "" : (row[col(name)] ?? "").trim());
      if (!row.some((cell) => cell?.trim())) continue;
      const code = skuKey(at("cod")).slice(0, 40);
      const name = at("denumire").slice(0, 200);
      if (!code || !name) {
        skipped++;
        continue;
      }
      if (seen.has(code)) continue;
      seen.add(code);

      const role = at("rol");
      const group = role || at("familie") || at("subcategorie").split(" / ").pop() || at("categorie") || "Diverse";
      const url = at("adresa");
      items.push({
        code,
        name,
        group,
        category: (role ? `Pulse — ${role}` : group).slice(0, 120),
        description: at("la ce foloseste").slice(0, 600) || null,
        url: url.startsWith(PORTAL) ? url : null,
      });
    }
    out.push({ name: sheet.name, items, skipped });
  }
  return out;
}

/** Ce e nou și ce are deja codul în catalog (și printre pozițiile inactive). */
export function planGraco(items: GracoItem[], existingSkus: (string | null)[]) {
  const have = new Set(existingSkus.map(skuKey).filter(Boolean));
  return {
    fresh: items.filter((item) => !have.has(skuKey(item.code))),
    existing: items.filter((item) => have.has(skuKey(item.code))),
  };
}

export function toCatalogRow(item: GracoItem, orgId: string, vatRate: number) {
  return {
    org_id: orgId,
    sku: item.code,
    name: item.name,
    category: item.category,
    description: item.description,
    unit: "buc",
    unit_price: 0,
    vat_rate: vatRate,
    price_on_request: true,
    price_with_vat: null,
    // Fără adresă de magazin: importul din shop nu o va socoti „dispărută”.
    shop_url: null,
    is_active: true,
    details: item.url ? { sursa: "graco", adresa_portal: item.url } : { sursa: "graco" },
  };
}
