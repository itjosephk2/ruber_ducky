"use client";

import { personaStyle } from "@/lib/personas";
import type { Cost } from "@/lib/types";
import { useAppState } from "./AppState";

const COST_LABEL: Record<Cost, string> = {
  free: "free",
  "free-tier": "free tier",
  paid: "paid",
};

// One model dropdown per persona. Choices are remembered in this browser (see AppState).
export function ModelPicker({ disabled }: { disabled: boolean }) {
  const { personas, models, modelChoices, setModelChoice } = useAppState();
  if (personas.length === 0 || models.length === 0) return null;

  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs">
      {personas.map((persona) => {
        const selected = models.find((m) => m.id === modelChoices[persona.id]);
        return (
          <label key={persona.id} className="flex items-center gap-1.5">
            <span className={`font-semibold ${personaStyle(persona.id).label}`}>
              {persona.name}
            </span>
            <select
              value={modelChoices[persona.id] ?? persona.default_model}
              onChange={(e) => setModelChoice(persona.id, e.target.value)}
              disabled={disabled}
              title={selected?.unavailable_reason ?? undefined}
              className="rounded-md border border-zinc-300 bg-white px-1.5 py-1 dark:border-zinc-700 dark:bg-zinc-900"
            >
              {models.map((m) => (
                <option
                  key={m.id}
                  value={m.id}
                  disabled={!m.available}
                  title={m.unavailable_reason ?? undefined}
                >
                  {m.name} · {COST_LABEL[m.cost]}
                  {m.available ? "" : " (unavailable)"}
                </option>
              ))}
            </select>
          </label>
        );
      })}
    </div>
  );
}
