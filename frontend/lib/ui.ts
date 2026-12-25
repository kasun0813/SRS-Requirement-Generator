// Shared Tailwind classes, so every button, field and card looks the same

const button =
  "inline-flex min-h-10 items-center justify-center gap-2 rounded-lg border px-4 py-2 text-sm font-semibold transition duration-200 enabled:active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50";

export const primaryButton = `${button} border-transparent bg-brand text-white enabled:shadow-brand enabled:hover:-translate-y-px enabled:hover:bg-brand-hover`;
export const primaryLink = `${button} border-transparent bg-brand text-white shadow-brand hover:-translate-y-px hover:bg-brand-hover`;
export const secondaryButton = `${button} border-line bg-raised text-ink enabled:hover:border-muted`;
export const secondaryLink = `${button} border-line bg-raised text-ink hover:border-muted`;

export const field =
  "w-full rounded-lg border border-line bg-field px-3.5 py-2.5 text-ink transition-colors placeholder:text-muted hover:border-muted focus:border-brand-text";
export const card = "rounded-2xl border border-line bg-card shadow-card";
export const pageTitle = "font-heading text-2xl font-semibold tracking-tight sm:text-3xl";
export const cardTitle = "font-heading text-lg font-semibold";
