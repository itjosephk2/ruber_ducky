// How each persona looks in the chat. Unknown personas get neutral colours.

const STYLES: Record<string, { label: string; bubble: string }> = {
  professor: {
    label: "text-indigo-700 dark:text-indigo-300",
    bubble: "border-indigo-200 bg-indigo-50/60 dark:border-indigo-900 dark:bg-indigo-950/40",
  },
  study_buddy: {
    label: "text-emerald-700 dark:text-emerald-300",
    bubble: "border-emerald-200 bg-emerald-50/60 dark:border-emerald-900 dark:bg-emerald-950/40",
  },
};

const NEUTRAL = {
  label: "text-zinc-600 dark:text-zinc-400",
  bubble: "border-zinc-200 bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900",
};

export function personaStyle(personaId: string | null) {
  return (personaId && STYLES[personaId]) || NEUTRAL;
}
