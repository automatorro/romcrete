"use client";

import { useState, useTransition } from "react";

import { setClientIndustry, setVisitNeed } from "@/app/teren/actions";
import {
  AVAILABILITY_LABELS,
  recommendSolutions,
  type Industry,
  type Need,
  type NeedStatus,
  type Solution,
} from "@/lib/industrii-tipuri";

type Props = {
  visitId: string;
  clientId: string;
  /** Industria firmei, dacă a fost aleasă. */
  industryId: string | null;
  /** Domeniul firmei: industriile lui apar primele în listă. */
  domainId: string | null;
  industries: Industry[];
  domainLabels: Record<string, string>;
  needs: Need[];
  solutions: Solution[];
  initial: Record<string, NeedStatus>;
};

/**
 * Nevoile tipice ale industriei firmei, de bifat în vizită. Agentul nu mai
 * improvizează întrebările: confirmă sau infirmă ce știm deja că cer firmele de
 * felul ăsta, iar răspunsurile rămân structurate și comparabile între firme.
 */
export function NeedsChecklist({
  visitId,
  clientId,
  industryId,
  domainId,
  industries,
  domainLabels,
  needs,
  solutions,
  initial,
}: Props) {
  const [statuses, setStatuses] = useState<Record<string, NeedStatus>>(initial);
  const [changing, setChanging] = useState(false);
  const [error, setError] = useState("");
  const [pending, startTransition] = useTransition();

  const industry = industries.find((i) => i.id === industryId) ?? null;
  const solutionById = new Map(solutions.map((s) => [s.id, s]));

  const pick = (id: string) => {
    setError("");
    startTransition(async () => {
      const res = await setClientIndustry(clientId, id || null);
      if (!res.ok) setError(res.error);
      else setChanging(false);
    });
  };

  const answer = (needId: string, status: NeedStatus) => {
    const next = statuses[needId] === status ? null : status;
    const before = statuses;
    setError("");
    setStatuses((cur) => {
      const copy = { ...cur };
      if (next) copy[needId] = next;
      else delete copy[needId];
      return copy;
    });
    startTransition(async () => {
      const res = await setVisitNeed(visitId, needId, next);
      if (!res.ok) {
        setStatuses(before);
        setError(res.error);
      }
    });
  };

  // Industriile domeniului firmei întâi; restul, grupate după domeniu.
  const groups = new Map<string, Industry[]>();
  for (const i of industries) {
    const key = i.domain_id ?? "";
    groups.set(key, [...(groups.get(key) ?? []), i]);
  }
  const order = [...groups.keys()].sort((a, b) => {
    if (a === (domainId ?? "")) return -1;
    if (b === (domainId ?? "")) return 1;
    if (!a) return 1;
    if (!b) return -1;
    return (domainLabels[a] ?? a).localeCompare(domainLabels[b] ?? b, "ro");
  });

  if (!industry || changing) {
    return (
      <section className="card mb-3 p-3" aria-label="Industria firmei">
        <label htmlFor="industrie" className="mb-1.5 block text-sm font-medium">
          {industry ? "Schimbă industria" : "În ce industrie lucrează firma?"}
        </label>
        <p className="hint mb-2">
          Cu industria aleasă, vezi nevoile pe care le au de obicei firmele de felul ăsta și le bifezi
          în loc să le scrii.
        </p>
        <select
          id="industrie"
          className="input min-h-11 w-full"
          value={industryId ?? ""}
          disabled={pending}
          onChange={(e) => pick(e.target.value)}
        >
          <option value="">Alege industria…</option>
          {order.map((key) => (
            <optgroup key={key || "altele"} label={key ? (domainLabels[key] ?? key) : "Alte industrii"}>
              {(groups.get(key) ?? []).map((i) => (
                <option key={i.id} value={i.id}>
                  {i.label}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
        {industry ? (
          <button type="button" className="mt-2 text-sm text-brand-700" onClick={() => setChanging(false)}>
            Renunț
          </button>
        ) : null}
        {error ? (
          <p role="alert" className="mt-2 text-sm text-red-700">
            {error}
          </p>
        ) : null}
      </section>
    );
  }

  const recommendations = recommendSolutions(needs, statuses, solutions);
  const sellable = recommendations.filter((r) => r.solution.availability !== "nu");
  const unmet = recommendations.filter((r) => r.solution.availability === "nu");
  const answered = needs.filter((n) => statuses[n.id]).length;

  return (
    <section className="card mb-3 p-3" aria-label="Nevoi tipice">
      <div className="flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <h2 className="text-sm font-semibold">Nevoi tipice</h2>
          <p className="text-xs text-neutral-500">
            {industry.label} · {answered}/{needs.length} discutate
          </p>
        </div>
        <button type="button" className="text-sm text-brand-700" onClick={() => setChanging(true)}>
          Schimbă industria
        </button>
      </div>

      {needs.length === 0 ? (
        <p className="hint mt-2">Pentru industria asta nu avem încă nevoi tipice.</p>
      ) : (
        <ul className="mt-2 space-y-2">
          {needs.map((n) => {
            const status = statuses[n.id];
            return (
              <li key={n.id} className="rounded-lg border border-neutral-200 p-2.5">
                <p className="text-sm">
                  <span className="text-neutral-500">Vrem să </span>
                  {n.label.charAt(0).toLowerCase() + n.label.slice(1)}
                </p>
                {n.fluid ? <p className="text-xs text-neutral-500">Material: {n.fluid}</p> : null}
                <div className="mt-2 flex gap-2">
                  <button
                    type="button"
                    aria-pressed={status === "da"}
                    onClick={() => answer(n.id, "da")}
                    className={`chip ${status === "da" ? "chip-on" : ""}`}
                  >
                    Da, are nevoie
                  </button>
                  <button
                    type="button"
                    aria-pressed={status === "nu"}
                    onClick={() => answer(n.id, "nu")}
                    className={`chip ${status === "nu" ? "chip-on" : ""}`}
                  >
                    Nu
                  </button>
                </div>
                {status === "da" ? (
                  <p className="mt-1.5 text-xs text-neutral-600">
                    Soluție: {solutionById.get(n.solution_id)?.label ?? n.solution_id}
                    {solutionById.get(n.solution_id)?.availability === "nu" ? " — nu o vindem încă" : ""}
                  </p>
                ) : null}
              </li>
            );
          })}
        </ul>
      )}

      {sellable.length > 0 ? (
        <div className="mt-3 rounded-lg bg-brand-50 p-2.5">
          <h3 className="text-sm font-semibold">De propus</h3>
          <ul className="mt-1 space-y-1.5 text-sm">
            {sellable.map(({ solution, needs: why }) => (
              <li key={solution.id}>
                <b>{solution.label}</b>
                <span className="text-xs text-neutral-500"> · {AVAILABILITY_LABELS[solution.availability]}</span>
                {solution.benefit ? <p className="text-xs text-neutral-600">{solution.benefit}</p> : null}
                {why.length > 1 ? (
                  <p className="text-xs text-neutral-500">Răspunde la {why.length} nevoi bifate.</p>
                ) : null}
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {unmet.length > 0 ? (
        <div className="mt-2 rounded-lg border border-dashed border-neutral-300 p-2.5">
          <h3 className="text-sm font-semibold">Cerere pe care nu o acoperim încă</h3>
          <p className="text-xs text-neutral-500">
            Nu le propune ca ofertă; rămân notate ca semnal pentru conducere.
          </p>
          <ul className="mt-1 space-y-1 text-sm">
            {unmet.map(({ solution }) => (
              <li key={solution.id}>{solution.label}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {error ? (
        <p role="alert" className="mt-2 text-sm text-red-700">
          {error}
        </p>
      ) : null}
    </section>
  );
}
