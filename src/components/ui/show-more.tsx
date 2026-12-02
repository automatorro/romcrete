import Link from "next/link";

/** Câte rânduri desenează o listă lungă dintr-o dată. */
export const PAGE_SIZE = 100;

/** Câte rânduri cere adresa (`?n=200`); fără parametru, o pagină. */
export function shownCount(n: string | string[] | undefined): number {
  const value = Number(n);
  return Number.isInteger(value) && value > PAGE_SIZE ? value : PAGE_SIZE;
}

/**
 * Sub o listă lungă: încă o porție de rânduri. Sute de carduri desenate deodată
 * se încarcă greu pe telefon. Lista rămâne pe loc, nu se derulează sus.
 */
export function ShowMore({
  shown,
  total,
  path,
  params,
}: {
  shown: number;
  total: number;
  path: string;
  /** Filtrele din adresă, care trebuie păstrate. */
  params: Record<string, string>;
}) {
  if (total <= shown) return null;

  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) if (value) query.set(key, value);
  query.set("n", String(shown + PAGE_SIZE));

  return (
    <div className="mt-3 text-center">
      <Link href={`${path}?${query}`} scroll={false} prefetch={false} className="btn btn-secondary">
        Arată încă {Math.min(PAGE_SIZE, total - shown)} (din {total - shown} rămase)
      </Link>
    </div>
  );
}
