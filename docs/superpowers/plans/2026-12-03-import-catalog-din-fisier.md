# Catalog: import din fișier — plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Ecran în aplicație care adaugă în catalog, dintr-un Excel Graco, produsele alese care lipsesc.

**Architecture:** Citirea tabelului și planul sunt funcții pure. Excelul se citește în browser (nu se trimite pe server), iar serverul primește doar produsele alese, în calupuri de 50, și le verifică din nou.

**Spec:** `docs/superpowers/specs/2026-12-03-import-catalog-din-fisier-design.md`

## Global Constraints

- Doar `insert`. Nicio poziție existentă nu se modifică, nu se șterge, nu se dezactivează.
- Coduri comparate fără diferență între litere mari și mici.
- `unit: "buc"`, `unit_price: 0`, `price_on_request: true`, `price_with_vat: null`, `is_active: true`, `shop_url: null`, TVA al firmei.
- Cel mult 500 de produse într-un import. Doar conducerea (`role !== "agent"`).
- Prețurile din fișier se ignoră. Texte în română.
- Fără commit fără cerere.

## Review Focus

- Același cod de două ori în fișier → o singură poziție (Task 1).
- Cod existent scris cu litere mici sau cu spații → „există deja” (Task 1).
- Fișier fără foaie cu „Cod” și „Denumire” → mesaj clar (Task 1, 2).
- Poziție existentă inactivă cu același cod → nu se adaugă încă una (Task 2: se citesc toate codurile).
- Apăsare dublă sau reîncercare → serverul reverifică codurile (Task 2).

### Task 1: Citirea foilor și planul

**Files:** Create `src/lib/graco-import.ts`, `scripts/test-graco-import.mjs`; modify `package.json` (`"test:graco": "node --test scripts/test-graco-import.mjs"`)

**Produces:**
- `type GracoItem = { code: string; name: string; group: string; category: string; description: string | null; url: string | null }`
- `type GracoSheet = { name: string; items: GracoItem[]; skipped: number }`
- `readSheets(sheets: { name: string; rows: string[][] }[]): GracoSheet[]` (foile fără coloanele Cod și Denumire lipsesc din rezultat)
- `planGraco(items: GracoItem[], existingSkus: (string | null)[]): { fresh: GracoItem[]; existing: GracoItem[] }`
- `toCatalogRow(item: GracoItem, orgId: string, vatRate: number)`, `MAX_IMPORT = 500`

- [ ] Teste pentru cele trei foi (Pulse, Produse, căutare), Review Focus 1–3, câmpurile din `toCatalogRow`, adresa din afara portalului ignorată. Expected: FAIL.
- [ ] Implementare. Expected: PASS.

### Task 2: Ecranul și scrierea

**Files:** Create `src/app/(app)/catalog/import-fisier/{page.tsx,actions.ts,file-import.tsx}`; modify `src/app/(app)/catalog/page.tsx` (buton „Import din fișier”)

**Consumes:** Task 1.

**Produces:** `addGracoItems(items: GracoItem[]): Promise<{ inserted: number; skipped: number; errors: string[] }>`

- [ ] Server action: verifică rolul, curăță intrarea, cel mult 50, recitește codurile, inserează; la cod dublat inserează pe rând și sare poziția.
- [ ] Pagina (codurile existente cu `allRows`) și componenta: fișier → foaie → grupe (nebifate) → previzualizare → „Adaugă în catalog”. `exceljs` încărcat doar la alegerea fișierului.
- [ ] `npx tsc --noEmit`, `npm run lint`, `npm run build`. Expected: fără erori.
- [ ] Probă în browser cu fișierul real (utilizatorul, în aplicația lui).
