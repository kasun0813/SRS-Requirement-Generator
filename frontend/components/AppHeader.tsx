"use client";

import Link from "next/link";
import Icon from "@/components/Icon";

export default function AppHeader() {
  function toggleTheme() {
    const isDark = !document.documentElement.classList.contains("dark");
    const apply = () => void document.documentElement.classList.toggle("dark", isDark);
    // Fade between the two modes in browsers that support it
    if (document.startViewTransition) document.startViewTransition(apply);
    else apply();

    try {
      localStorage.setItem("theme", isDark ? "dark" : "light");
    } catch {
      // The browser blocks storage, so the choice lasts until the page reloads
    }
  }

  return (
    <header className="sticky top-0 z-30 flex h-15 shrink-0 items-center justify-between border-b border-line bg-linear-to-b from-(--bar-top) to-(--bar-bottom) px-4 sm:px-6">
      <Link href="/" className="flex items-center gap-2.5 font-heading text-lg font-semibold">
        <span className="rounded-md bg-linear-to-b from-[#7040c4] to-[#5b21b6] px-2 py-1 text-sm font-bold text-white">
          SRS
        </span>
        Generator
      </Link>
      <button
        onClick={toggleTheme}
        aria-label="Switch between light and dark mode"
        className="grid size-10 place-items-center rounded-lg transition-colors hover:bg-badge"
      >
        <span className="dark:hidden">
          <Icon name="sun" size={18} />
        </span>
        <span className="hidden dark:block">
          <Icon name="moon" size={18} />
        </span>
      </button>
      <span
        aria-hidden="true"
        className="scroll-line absolute inset-x-0 -bottom-px h-0.5 bg-linear-to-r from-brand to-brand-text"
      />
    </header>
  );
}
