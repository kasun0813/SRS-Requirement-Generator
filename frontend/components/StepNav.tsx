"use client";

import { useEffect, useRef } from "react";
import Icon from "@/components/Icon";
import { STEPS, isDone, isOpen, type StepId } from "@/lib/steps";
import type { Project } from "@/lib/types";

type Props = {
  project: Project;
  active: StepId;
  onSelect: (step: StepId) => void;
};

// A list on the left on computers, and a row that scrolls sideways on phones
export default function StepNav({ project, active, onSelect }: Props) {
  const navRef = useRef<HTMLElement>(null);

  // On a phone, scroll the row so the open step is in view
  useEffect(() => {
    const nav = navRef.current;
    const button = nav?.querySelector<HTMLElement>("[aria-current]");
    if (nav && button)
      nav.scrollLeft = button.offsetLeft - (nav.clientWidth - button.offsetWidth) / 2;
  }, [active]);

  return (
    <nav
      ref={navRef}
      aria-label="Project steps"
      className="relative -mx-4 overflow-x-auto px-4 py-1 lg:mx-0 lg:overflow-visible lg:p-0"
    >
      <ol className="flex gap-1 lg:flex-col">
        {STEPS.map((step, index) => {
          const open = isOpen(step.id, project);
          const done = isDone(step.id, project);
          const selected = step.id === active;
          return (
            <li key={step.id} className="shrink-0">
              <button
                onClick={() => onSelect(step.id)}
                disabled={!open}
                aria-current={selected ? "step" : undefined}
                className={`flex w-full items-center gap-3 rounded-lg border px-2.5 py-2 text-left text-[15px] ${
                  selected
                    ? "border-brand-line bg-brand-soft font-semibold"
                    : "border-transparent enabled:hover:bg-raised disabled:cursor-not-allowed disabled:text-muted"
                }`}
              >
                <span
                  className={`grid size-6 shrink-0 place-items-center rounded-full text-xs font-bold ${
                    selected ? "bg-brand text-white" : "bg-badge"
                  }`}
                >
                  {selected || (open && !done) ? (
                    index + 1
                  ) : (
                    <Icon name={done ? "check" : "lock"} size={13} />
                  )}
                </span>
                {step.label}
                {done && <span className="sr-only"> (done)</span>}
                {!open && <span className="sr-only"> (locked)</span>}
              </button>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
