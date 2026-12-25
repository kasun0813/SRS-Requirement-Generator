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

  const pillRef = useRef<HTMLSpanElement>(null);

  // Slide the highlight to the open step. On a phone, also scroll the row to it.
  useEffect(() => {
    const nav = navRef.current;
    const pill = pillRef.current;
    if (!nav || !pill) return;

    function movePill() {
      const button = nav?.querySelector<HTMLElement>("[aria-current]");
      if (!nav || !pill || !button) return;
      pill.style.width = `${button.offsetWidth}px`;
      pill.style.height = `${button.offsetHeight}px`;
      pill.style.transform = `translate(${button.offsetLeft}px, ${button.offsetTop}px)`;
      nav.scrollTo({ left: button.offsetLeft - (nav.clientWidth - button.offsetWidth) / 2 });
    }

    movePill();
    const observer = new ResizeObserver(movePill);
    observer.observe(nav);
    return () => observer.disconnect();
  }, [active]);

  return (
    <nav
      ref={navRef}
      aria-label="Project steps"
      className="relative -mx-4 overflow-x-auto [scrollbar-width:none] px-4 py-1 lg:mx-0 lg:overflow-visible lg:p-0"
    >
      <span
        ref={pillRef}
        aria-hidden="true"
        className="absolute top-0 left-0 rounded-lg border border-brand-line bg-brand-soft transition-all duration-400 ease-out"
      />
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
                className={`relative flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left text-[15px] ${
                  selected
                    ? "font-semibold"
                    : "transition-colors enabled:hover:bg-raised disabled:cursor-not-allowed disabled:text-muted"
                }`}
              >
                <span
                  className={`grid size-6 shrink-0 place-items-center rounded-full text-xs font-bold transition-colors duration-300 ${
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
