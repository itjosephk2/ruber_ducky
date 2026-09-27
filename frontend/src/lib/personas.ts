// How each persona looks in the chat. Unknown personas get neutral colours.

interface PersonaStyle {
  label: string; // the name's text colour
  avatar: string; // the round badge next to each reply
  dot: string; // small colour marker, e.g. in the model picker
}

const STYLES: Record<string, PersonaStyle> = {
  professor: {
    label: "text-indigo-700 dark:text-indigo-300",
    avatar: "bg-indigo-600 text-white dark:bg-indigo-500",
    dot: "bg-indigo-500",
  },
  study_buddy: {
    label: "text-emerald-700 dark:text-emerald-300",
    avatar: "bg-emerald-600 text-white dark:bg-emerald-500",
    dot: "bg-emerald-500",
  },
};

const NEUTRAL: PersonaStyle = {
  label: "text-zinc-700 dark:text-zinc-300",
  avatar: "bg-zinc-500 text-white",
  dot: "bg-zinc-400",
};

export function personaStyle(personaId: string | null): PersonaStyle {
  return (personaId && STYLES[personaId]) || NEUTRAL;
}
