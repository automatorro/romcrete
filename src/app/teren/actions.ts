"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";

import { todayRo } from "@/lib/agenda";
import { requireOrg } from "@/lib/auth";
import { getAllDomains, getDomains } from "@/lib/domenii";
import { termsForClient } from "@/lib/conditii";
import { sheetForNewLine } from "@/lib/fisa-magazin";
import { pickSheet } from "@/lib/fisa-produs";
import { isManualKind } from "@/lib/istoric";
import { createClient } from "@/lib/supabase/server";
import type { Answers, Notes } from "@/lib/teren";

/** Datele de identificare ale firmei, așa cum vin din `CompanyFields`. */
function companyFromForm(formData: FormData) {
  const text = (key: string) => String(formData.get(key) ?? "").trim() || null;
  return {
    name: String(formData.get("name") ?? "").trim(),
    contact_person: text("contact_person"),
    phone: text("phone"),
    email: text("email"),
    cui: text("cui"),
    reg_com: text("reg_com"),
    address: text("address"),
    city: text("city"),
    county: text("county"),
    activity_domain: text("activity_domain"),
  };
}

const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;

/**
 * Revalidează ecranele care arată agenda, lista de vizite și istoricul unei
 * firme: tot ce se schimbă când se salvează o vizită, un pas sau un contact.
 */
function refreshClient(clientId: string) {
  revalidatePath("/teren");
  revalidatePath("/teren/firme");
  revalidatePath("/teren/vizite");
  revalidatePath(`/teren/firma/${clientId}`);
  revalidatePath(`/clienti/${clientId}`);
}

/** Creează firma (dacă e nouă) și deschide o vizită pe ea. */
export async function startVisit(formData: FormData) {
  const { orgId, user } = await requireOrg();
  const supabase = await createClient();

  let clientId = String(formData.get("client_id") ?? "").trim();

  if (!clientId) {
    const company = companyFromForm(formData);
    if (!company.name) {
      redirect(`/teren/vizita/noua?nou=1&eroare=${encodeURIComponent("Numele firmei este obligatoriu.")}`);
    }
    if (company.activity_domain && (company.activity_domain.length < 2 || company.activity_domain.length > 120)) {
      redirect(`/teren/vizita/noua?nou=1&eroare=${encodeURIComponent("Activitatea trebuie să aibă între 2 și 120 de caractere.")}`);
    }
    const domainId = String(formData.get("domain") ?? "").trim();
    const domains = await getDomains(orgId);
    if (!domains.some((domain) => domain.id === domainId)) {
      redirect(`/teren/vizita/noua?nou=1&eroare=${encodeURIComponent("Alege domeniul de activitate pentru întrebările vizitei.")}`);
    }

    const { data: created, error } = await supabase
      .from("clients")
      .insert({
        org_id: orgId,
        ...company,
        // Domeniul hotărăște întrebările din vizită și unitatea de calcul.
        domain: domainId,
        activity_domain: company.activity_domain,
        owner_agent_id: user.id,
      })
      .select("id")
      .single();

    if (error || !created) {
      redirect(`/teren/vizita/noua?nou=1&eroare=${encodeURIComponent(error?.message ?? "Firma nu s-a putut salva.")}`);
    }
    clientId = created.id;
  }

  // Ziua o dă aplicația, după ceasul din România: implicit azi, sau ziua din
  // „Vizitele mele” când agentul trece vizitele din agenda de hârtie.
  const today = todayRo();
  const chosen = String(formData.get("visit_date") ?? "");
  const visitDate = ISO_DAY.test(chosen) && chosen <= today ? chosen : today;

  const { data: visit, error } = await supabase
    .from("visits")
    .insert({ org_id: orgId, client_id: clientId, agent_id: user.id, visit_date: visitDate })
    .select("id")
    .single();

  if (error || !visit) return;

  refreshClient(clientId);
  redirect(`/teren/vizita/${visit.id}`);
}

/** Completează sau corectează datele firmei din fișa ei de pe teren. */
export async function updateCompany(formData: FormData) {
  await requireOrg();
  const clientId = String(formData.get("client_id") ?? "");
  const company = companyFromForm(formData);
  if (!clientId || !company.name) return;
  if (company.activity_domain && (company.activity_domain.length < 2 || company.activity_domain.length > 120)) {
    redirect(`/teren/firma/${clientId}?eroare=${encodeURIComponent("Activitatea trebuie să aibă între 2 și 120 de caractere.")}`);
  }
  const domainId = String(formData.get("domain") ?? "").trim();
  const { orgId } = await requireOrg();
  if (!(await getAllDomains(orgId)).some((domain) => domain.id === domainId)) {
    redirect(`/teren/firma/${clientId}?eroare=${encodeURIComponent("Alege un domeniu valid.")}`);
  }

  const supabase = await createClient();
  const { error } = await supabase.from("clients").update({ ...company, domain: domainId }).eq("id", clientId);

  if (error) redirect(`/teren/firma/${clientId}?eroare=${encodeURIComponent(error.message)}`);

  refreshClient(clientId);
  revalidatePath("/clienti");
  redirect(`/teren/firma/${clientId}`);
}

/** Alege industria firmei (sau o scoate). Hotărăște ce nevoi tipice apar în vizită. */
export async function setClientIndustry(
  clientId: string,
  industryId: string | null,
): Promise<{ ok: true } | { ok: false; error: string }> {
  await requireOrg();
  const supabase = await createClient();
  if (industryId) {
    const { data } = await supabase.from("industries").select("id").eq("id", industryId).maybeSingle();
    if (!data) return { ok: false, error: "Industria aleasă nu există." };
  }
  const { data, error } = await supabase
    .from("clients")
    .update({ industry_id: industryId })
    .eq("id", clientId)
    .select("id")
    .maybeSingle();
  if (error) return { ok: false, error: error.message };
  if (!data) return { ok: false, error: "Firma nu mai există sau nu o poți modifica." };

  refreshClient(clientId);
  return { ok: true };
}

/**
 * Notează ce a răspuns clientul la o nevoie tipică: „da”, „nu” sau (null) încă
 * nu s-a discutat. Se salvează la fiecare atingere, separat de restul vizitei.
 */
export async function setVisitNeed(
  visitId: string,
  needId: string,
  status: "da" | "nu" | null,
): Promise<{ ok: true } | { ok: false; error: string }> {
  await requireOrg();
  if (status !== null && status !== "da" && status !== "nu") {
    return { ok: false, error: "Răspuns necunoscut." };
  }
  const supabase = await createClient();
  const { data: visit } = await supabase.from("visits").select("id").eq("id", visitId).maybeSingle();
  if (!visit) return { ok: false, error: "Vizita nu mai există sau nu o poți modifica." };

  const { error } =
    status === null
      ? await supabase.from("visit_needs").delete().eq("visit_id", visitId).eq("need_id", needId)
      : await supabase
          .from("visit_needs")
          .upsert(
            { visit_id: visitId, need_id: needId, status, updated_at: new Date().toISOString() },
            { onConflict: "visit_id,need_id" },
          );
  if (error) return { ok: false, error: error.message };

  revalidatePath(`/teren/vizita/${visitId}`);
  return { ok: true };
}

/**
 * Salvarea vizitei. Se apelează des, din formular, la fiecare modificare —
 * de aceea scrie tot conținutul dintr-o dată și nu redirecționează.
 */
export async function saveVisit(
  visitId: string,
  payload: {
    answers: Answers;
    notes: Notes;
    pump_skus: string[];
    next_step_date: string | null;
    visit_date: string;
    report_contact: string;
    report_discussion: string;
    report_outcome: string;
    report_proposal_made: boolean | null;
    report_next_visit_date: string | null;
    report_observations: string;
  },
): Promise<{ ok: true } | { ok: false; error: string }> {
  await requireOrg();
  // O vizită nu poate fi în viitor: ar ieși din raportul săptămânii în care s-a făcut.
  if (!ISO_DAY.test(payload.visit_date) || payload.visit_date > todayRo()) {
    return { ok: false, error: "Data vizitei trebuie să fie azi sau o zi trecută." };
  }
  const supabase = await createClient();

  const { data: saved, error } = await supabase
    .from("visits")
    .update({
      answers: payload.answers,
      notes: payload.notes,
      pump_skus: payload.pump_skus,
      next_step_date: payload.next_step_date || null,
      visit_date: payload.visit_date,
      report_contact: payload.report_contact.trim() || null,
      report_discussion: payload.report_discussion.trim() || null,
      report_outcome: payload.report_outcome.trim() || null,
      report_proposal_made: payload.report_proposal_made,
      report_next_visit_date: payload.report_next_visit_date || null,
      report_observations: payload.report_observations.trim() || null,
    })
    .eq("id", visitId)
    .select("client_id")
    .maybeSingle();

  if (error) return { ok: false, error: error.message };
  if (!saved) return { ok: false, error: "Vizita nu mai există sau nu o poți modifica." };

  refreshClient(saved.client_id as string);
  revalidatePath(`/teren/vizita/${visitId}`);
  return { ok: true };
}

/**
 * Ziua aleasă în panoul de dată: butoanele rapide o trimit direct, „Alege” trimite
 * „custom” și ziua vine din calendar. `undefined` = alegere invalidă, nu se face nimic.
 */
function pickedDay(formData: FormData): string | null | undefined {
  const date = String(formData.get("date") ?? "");
  if (date === "custom") {
    const custom = String(formData.get("custom") ?? "");
    return ISO_DAY.test(custom) ? custom : undefined;
  }
  return ISO_DAY.test(date) ? date : null;
}

/** Vizita care poartă pasul următor, cu tot ce trebuie ca să-l mutăm și să-l notăm. */
async function stepVisit(visitId: string) {
  const supabase = await createClient();
  const { data } = await supabase
    .from("visits")
    .select("id, org_id, client_id, next_step_date")
    .eq("id", visitId)
    .maybeSingle();
  return data as { id: string; org_id: string; client_id: string; next_step_date: string | null } | null;
}

/**
 * „✓ Făcut”: se notează în istoric ce s-a întâmplat (telefon, email, întâlnire),
 * apoi pasul se mută pe ziua în care revii sau, fără dată, se închide.
 */
export async function completeStep(formData: FormData) {
  const { user } = await requireOrg();
  const visit = await stepVisit(String(formData.get("visit_id") ?? ""));
  if (!visit) return;

  const kind = String(formData.get("kind") ?? "");
  // Fără dată înseamnă „nu mai revin”; o dată din calendar lipsă nu închide pasul.
  const next = pickedDay(formData);
  if (next === undefined) return;

  const supabase = await createClient();
  await supabase.from("client_activities").insert({
    org_id: visit.org_id,
    client_id: visit.client_id,
    agent_id: user.id,
    kind: isManualKind(kind) ? kind : "nota",
    body: String(formData.get("body") ?? "").trim() || null,
    visit_id: visit.id,
    step_from: visit.next_step_date,
    step_to: next,
  });

  await supabase
    .from("visits")
    .update(next ? { next_step_date: next, next_step_done_at: null } : { next_step_done_at: new Date().toISOString() })
    .eq("id", visit.id);

  refreshClient(visit.client_id);
}

/** „Amână”: pasul rămâne deschis, pe altă zi, iar mutarea rămâne în istoric. */
export async function postponeStep(formData: FormData) {
  const { user } = await requireOrg();
  const visit = await stepVisit(String(formData.get("visit_id") ?? ""));
  const date = pickedDay(formData);
  if (!visit || !date) return;

  const supabase = await createClient();
  await supabase.from("client_activities").insert({
    org_id: visit.org_id,
    client_id: visit.client_id,
    agent_id: user.id,
    kind: "pas_amanat",
    body: String(formData.get("body") ?? "").trim() || null,
    visit_id: visit.id,
    step_from: visit.next_step_date,
    step_to: date,
  });

  await supabase
    .from("visits")
    .update({ next_step_date: date, next_step_done_at: null })
    .eq("id", visit.id);

  refreshClient(visit.client_id);
}

/** Notează în istoricul firmei un telefon, un email, o întâlnire sau o notă. */
export async function logActivity(
  formData: FormData,
): Promise<{ ok: true } | { ok: false; error: string }> {
  const { orgId, user } = await requireOrg();
  const clientId = String(formData.get("client_id") ?? "");
  const kind = String(formData.get("kind") ?? "");
  const body = String(formData.get("body") ?? "").trim();
  const date = String(formData.get("date") ?? "");
  if (!clientId || !isManualKind(kind)) return { ok: false, error: "Alege firma și modul de contactare." };
  // Un contact nu se notează în viitor: ar apărea în raportul unei săptămâni încă netrecute.
  if (ISO_DAY.test(date) && date > todayRo()) {
    return { ok: false, error: "Contactarea nu poate fi înregistrată pentru o zi viitoare." };
  }

  // O zi din trecut se notează la prânz, ca ordinea din istoric să rămână firească.
  const occurred = ISO_DAY.test(date) && date !== todayRo() ? `${date}T12:00:00Z` : new Date().toISOString();

  const supabase = await createClient();
  const { data, error } = await supabase
    .from("client_activities")
    .insert({
      org_id: orgId,
      client_id: clientId,
      agent_id: user.id,
      kind,
      body: body || null,
      occurred_at: occurred,
    })
    .select("id")
    .single();
  if (error) return { ok: false, error: `Activitatea nu s-a putut salva: ${error.message}` };
  if (!data) return { ok: false, error: "Activitatea nu s-a putut salva în istoricul firmei." };

  refreshClient(clientId);
  return { ok: true };
}

/** Din „Vizitele mele”: un telefon, email sau WhatsApp trecut din agendă, pe ziua lui. */
export async function logContactFromList(
  formData: FormData,
): Promise<{ ok: true } | { ok: false; error: string }> {
  const kind = String(formData.get("kind") ?? "");
  if (!["telefon", "email", "whatsapp"].includes(kind)) {
    return { ok: false, error: "Alege telefon, email sau WhatsApp." };
  }
  return logActivity(formData);
}

/** Înregistrează apelul/emailul înainte de a deschide aplicația telefonului sau de email. */
export async function recordContactAction(
  clientId: string,
  kind: "telefon" | "email",
): Promise<{ ok: true } | { ok: false; error: string }> {
  const { orgId, user } = await requireOrg();
  if (!clientId || (kind !== "telefon" && kind !== "email")) {
    return { ok: false, error: "Contactarea nu a putut fi înregistrată." };
  }

  const supabase = await createClient();
  const { data, error } = await supabase
    .from("client_activities")
    .insert({
      org_id: orgId,
      client_id: clientId,
      agent_id: user.id,
      kind,
      body: kind === "telefon" ? "Apel inițiat din fișa firmei." : "Email deschis din fișa firmei.",
    })
    .select("id")
    .single();
  if (error) return { ok: false, error: `Contactarea nu s-a putut salva: ${error.message}` };
  if (!data) return { ok: false, error: "Contactarea nu s-a putut salva în istoricul firmei." };

  refreshClient(clientId);
  revalidatePath("/teren/vizite");
  return { ok: true };
}

/** Șterge o notă din istoric. RLS lasă doar autorul sau conducerea. */
export async function deleteActivity(formData: FormData) {
  await requireOrg();
  const id = String(formData.get("id") ?? "");
  const clientId = String(formData.get("client_id") ?? "");
  if (!id) return;

  const supabase = await createClient();
  await supabase.from("client_activities").delete().eq("id", id);

  refreshClient(clientId);
}

/**
 * Încheie vizita. Formularul a verificat deja că există pasul următor și data
 * lui; aici se închid pașii rămași deschiși din vizitele anterioare la aceeași
 * firmă, ca agenda și raportul să nu-i mai numere ca restanți.
 */
export async function finishVisit(visitId: string) {
  await requireOrg();
  const supabase = await createClient();

  const { data: visit } = await supabase
    .from("visits")
    .select("id, client_id, visit_date")
    .eq("id", visitId)
    .maybeSingle();
  if (!visit) return;

  // Se închid doar pașii vizitelor de dinainte: o vizită trecută din agendă
  // după una mai nouă nu trebuie să închidă pasul stabilit în cea nouă.
  await supabase
    .from("visits")
    .update({ next_step_done_at: new Date().toISOString() })
    .eq("client_id", visit.client_id)
    .neq("id", visit.id)
    .lte("visit_date", visit.visit_date)
    .is("next_step_done_at", null);

  // Invers, dacă firma are deja o vizită mai nouă, pasul valabil e al aceleia:
  // pasul vizitei trecute acum din agendă se închide, ca să nu rămână restant.
  const { count: newer } = await supabase
    .from("visits")
    .select("id", { count: "exact", head: true })
    .eq("client_id", visit.client_id)
    .gt("visit_date", visit.visit_date);
  if (newer) {
    await supabase
      .from("visits")
      .update({ next_step_done_at: new Date().toISOString() })
      .eq("id", visit.id)
      .is("next_step_done_at", null);
  }

  refreshClient(visit.client_id);
  // O vizită dintr-o zi trecută se trece de obicei din agendă, una după alta:
  // agentul se întoarce în lista săptămânii, nu pe ecranul de azi.
  if (visit.visit_date < todayRo()) {
    redirect(`/teren/vizite?tip=saptamana&data=${visit.visit_date}&incheiat=${visit.id}`);
  }
  redirect(`/teren?incheiat=${visit.id}`);
}

export async function deleteVisit(formData: FormData) {
  await requireOrg();
  const visitId = String(formData.get("visit_id") ?? "");
  const clientId = String(formData.get("client_id") ?? "");
  // Din lista de vizite, agentul rămâne pe lista lui; altfel, pe fișa firmei.
  const inapoi = String(formData.get("inapoi") ?? "");
  if (!visitId) return;

  const supabase = await createClient();
  await supabase.from("visits").delete().eq("id", visitId);

  refreshClient(clientId);
  if (inapoi.startsWith("/teren/vizite")) redirect(inapoi);
  redirect(clientId ? `/teren/firma/${clientId}` : "/teren");
}

/**
 * Deschide o ofertă pornind de la vizită: preia clientul și modelele discutate,
 * cu prețul din catalog la momentul ofertei. Cantitatea pornește de la 1 —
 * vizita înregistrează ce s-a discutat, nu câte bucăți.
 */
export async function createQuoteFromVisit(formData: FormData) {
  const { orgId, organization, user } = await requireOrg();
  const visitId = String(formData.get("visit_id") ?? "");
  if (!visitId) return;

  const supabase = await createClient();

  // O vizită produce o singură ofertă activă: a doua apăsare o deschide pe prima.
  // Dacă oferta a fost arhivată, se face una nouă.
  const { data: existing } = await supabase
    .from("quotes")
    .select("id")
    .eq("visit_id", visitId)
    .is("archived_at", null)
    .limit(1)
    .maybeSingle();
  if (existing) redirect(`/teren/oferta/${existing.id}`);

  const { data: visit } = await supabase
    .from("visits")
    .select("id, client_id, pump_skus")
    .eq("id", visitId)
    .maybeSingle();
  if (!visit) return;

  const { data: number } = await supabase.rpc("next_quote_number", { p_org: orgId });
  if (!number) return;

  const { data: quote } = await supabase
    .from("quotes")
    .insert({
      org_id: orgId,
      client_id: visit.client_id,
      visit_id: visit.id,
      number,
      status: "draft",
      terms: await termsForClient(supabase, visit.client_id, organization.quote_terms),
      created_by: user.id,
    })
    .select("id")
    .single();
  if (!quote) return;

  const skus = (visit.pump_skus ?? []) as string[];
  if (skus.length) {
    const { data: items } = await supabase
      .from("catalog_items")
      .select("id, sku, name, description, unit, unit_price, vat_rate, is_service, shop_url, intro, package_contents, specs_text, benefits, recommendations, applications")
      .eq("org_id", orgId)
      .in("sku", skus);

    // Ordinea de pe ofertă o dă ordinea în care agentul a ales modelele.
    const bySku = new Map((items ?? []).map((i) => [i.sku as string, i]));
    // Fișa fiecărui produs, completată din magazin unde catalogul n-o are (în paralel).
    const sheets = new Map(
      await Promise.all(
        (items ?? []).map(async (item) => [item.id as string, await sheetForNewLine(supabase, item)] as const),
      ),
    );
    const lines = skus
      .map((sku, index) => {
        const item = bySku.get(sku);
        if (!item) return null;
        return {
          quote_id: quote.id,
          catalog_item_id: item.id,
          position: index + 1,
          name: item.name,
          description: item.description,
          unit: item.unit,
          quantity: 1,
          unit_price: item.unit_price,
          vat_rate: item.vat_rate,
          is_service: Boolean(item.is_service),
          ...(sheets.get(item.id) ?? pickSheet(item)),
        };
      })
      .filter((l) => l !== null);

    if (lines.length) await supabase.from("quote_items").insert(lines);
  }

  revalidatePath("/oferte");
  revalidatePath(`/teren/vizita/${visitId}`);
  redirect(`/teren/oferta/${quote.id}`);
}
