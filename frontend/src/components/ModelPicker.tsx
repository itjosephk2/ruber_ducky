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
    <div className="flex flex-wrap items-center gap-x-1 gap-y-1 text-xs text-zinc-500">
      {personas.map((persona) => {
        const selected = models.find((m) => m.id === modelChoices[persona.id]);
        return (
          <label
            key={persona.id}
            className="flex items-center gap-1.5 rounded-md py-0.5 pl-2 hover:bg-zinc-100 dark:hover:bg-zinc-800/60"
          >
            <span aria-hidden className={`size-1.5 rounded-full ${personaStyle(persona.id).dot}`} />
            <span>{persona.name}</span>
            <select
              value={modelChoices[persona.id] ?? persona.default_model}
              onChange={(e) => setModelChoice(persona.id, e.target.value)}
              disabled={disabled}
              title={selected?.unavailable_reason ?? undefined}
              className="cursor-pointer bg-transparent py-0.5 pr-1 font-medium text-zinc-700 focus:outline-none disabled:cursor-default disabled:opacity-60 dark:text-zinc-300"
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
