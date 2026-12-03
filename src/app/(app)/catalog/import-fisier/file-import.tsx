"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { addGracoItems, type AddResult } from "@/app/(app)/catalog/import-fisier/actions";
import { MAX_IMPORT, planGraco, readSheets, type GracoItem, type GracoSheet } from "@/lib/graco-import";

const CHUNK = 50;

/** Excelul se citește în browser: pe server ajung doar produsele alese. */
async function readFile(file: File): Promise<GracoSheet[]> {
  const { default: ExcelJS } = await import("exceljs");
  const book = new ExcelJS.Workbook();
  await book.xlsx.load(await file.arrayBuffer());
  return readSheets(
    book.worksheets.map((sheet) => {
      const rows: string[][] = [];
      sheet.eachRow((row) => {
        const cells: string[] = [];
        for (let col = 1; col <= sheet.columnCount; col++) {
          const value = row.getCell(col).value;
          // Un cod scris ca număr rămâne cu toate cifrele.
          cells.push(typeof value === "number" ? String(value) : (row.getCell(col).text ?? ""));
        }
        rows.push(cells);
      });
      return { name: sheet.name, rows };
    }),
  );
}

export function FileImport({ existingSkus }: { existingSkus: (string | null)[] }) {
  const router = useRouter();
  const [sheets, setSheets] = useState<GracoSheet[]>([]);
  const [sheetName, setSheetName] = useState("");
  const [chosen, setChosen] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [done, setDone] = useState<AddResult | null>(null);

  const sheet = sheets.find((s) => s.name === sheetName);
  const groups = new Map<string, number>();
  for (const item of sheet?.items ?? []) groups.set(item.group, (groups.get(item.group) ?? 0) + 1);
  const selected = sheet?.items.filter((item) => chosen.includes(item.group)) ?? [];
  const plan = planGraco(selected, existingSkus);
  const tooMany = plan.fresh.length > MAX_IMPORT;

  async function pick(file: File | undefined) {
    setSheets([]);
    setChosen([]);
    setError("");
    setDone(null);
    if (!file) return;
    setBusy("Se citește fișierul…");
    try {
      const read = await readFile(file);
      if (!read.length) setError("Nicio foaie nu are coloanele „Cod” și „Denumire” pe primul rând.");
      setSheets(read);
      setSheetName(read[0]?.name ?? "");
    } catch {
      setError("Fișierul nu a putut fi citit. Alege un Excel valid (.xlsx).");
    }
    setBusy("");
  }

  async function add(items: GracoItem[]) {
    setError("");
    const total: AddResult = { inserted: 0, skipped: 0, errors: [] };
    try {
      for (let i = 0; i < items.length; i += CHUNK) {
        setBusy(`Se adaugă… ${i} din ${items.length}`);
        const result = await addGracoItems(items.slice(i, i + CHUNK));
        total.inserted += result.inserted;
        total.skipped += result.skipped;
        total.errors.push(...result.errors);
      }
    } catch {
      setError(`Importul s-a oprit după ${total.inserted} poziții adăugate. Apasă din nou: ce a intrat nu se dublează.`);
    }
    setBusy("");
    setDone(total);
    setChosen([]);
    router.refresh();
  }

  return (
    <div className="card space-y-4 p-4">
      <div>
        <label className="label" htmlFor="graco-file">
          Fișier Excel (.xlsx), de exemplu ce-putem-vinde.xlsx
        </label>
        <input
          id="graco-file"
          type="file"
          accept=".xlsx"
          className="input"
          disabled={Boolean(busy)}
          onChange={(e) => pick(e.target.files?.[0])}
        />
      </div>

      {busy ? <p role="status" className="text-sm text-neutral-600">{busy}</p> : null}
      {error ? <p role="alert" className="notice-error">{error}</p> : null}
      {done ? (
        <p role="status" className="notice-ok">
          Adăugate: {done.inserted}. Existau deja: {done.skipped}.
          {done.errors.length ? ` Cu erori: ${done.errors.length} (${done.errors.slice(0, 5).join("; ")}).` : ""}
        </p>
      ) : null}

      {sheet ? (
        <>
          <div>
            <label className="label" htmlFor="graco-sheet">
              Foaia
            </label>
            <select
              id="graco-sheet"
              className="input"
              value={sheetName}
              disabled={Boolean(busy)}
              onChange={(e) => {
                setSheetName(e.target.value);
                setChosen([]);
              }}
            >
              {sheets.map((s) => (
                <option key={s.name} value={s.name}>
                  {s.name} ({s.items.length} produse)
                </option>
              ))}
            </select>
            {sheet.skipped ? (
              <p className="mt-1 text-sm text-neutral-500">
                {sheet.skipped} rânduri fără cod sau denumire sunt sărite.
              </p>
            ) : null}
          </div>

          <fieldset className="space-y-1" disabled={Boolean(busy)}>
            <legend className="label">Ce grupe adaugi</legend>
            <div className="max-h-72 overflow-y-auto">
              {[...groups].map(([group, count]) => (
                <label key={group} className="flex min-h-10 items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={chosen.includes(group)}
                    onChange={(e) =>
                      setChosen((now) => (e.target.checked ? [...now, group] : now.filter((g) => g !== group)))
                    }
                  />
                  {group} ({count})
                </label>
              ))}
            </div>
          </fieldset>

          {selected.length ? (
            <div className="space-y-2 text-sm">
              <p>
                <strong>{plan.fresh.length} noi</strong>, {plan.existing.length} există deja în catalog.
              </p>
              {[
                { title: "Produse noi", items: plan.fresh },
                { title: "Există deja", items: plan.existing },
              ].map(({ title, items }) =>
                items.length ? (
                  <details key={title}>
                    <summary className="cursor-pointer text-neutral-600">
                      {title} ({items.length})
                    </summary>
                    <ul className="mt-1 max-h-60 list-disc overflow-y-auto pl-5">
                      {items.slice(0, MAX_IMPORT).map((item) => (
                        <li key={item.code}>
                          {item.code}: {item.name}
                        </li>
                      ))}
                    </ul>
                  </details>
                ) : null,
              )}
            </div>
          ) : null}

          {tooMany ? (
            <p role="alert" className="notice-error">
              Cel mult {MAX_IMPORT} de produse într-un import. Debifează câteva grupe.
            </p>
          ) : null}

          <button
            type="button"
            className="btn btn-ok"
            disabled={Boolean(busy) || tooMany || !plan.fresh.length}
            onClick={() => add(plan.fresh)}
          >
            Adaugă în catalog
          </button>
        </>
      ) : null}
    </div>
  );
}
