"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { scrollToTop } from "@/lib/scroll";

// Appears after scrolling down in a long document
export default function ScrollTopButton() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const update = () => setVisible(window.scrollY > 700);
    update();
    window.addEventListener("scroll", update, { passive: true });
    return () => window.removeEventListener("scroll", update);
  }, []);

  return (
    <button
      onClick={scrollToTop}
      aria-label="Back to top"
      className={`fixed right-5 bottom-5 z-20 grid size-11 place-items-center rounded-full border border-line bg-raised shadow-lg transition duration-300 hover:border-brand-text ${
        visible ? "" : "pointer-events-none invisible translate-y-3 opacity-0"
      }`}
    >
      <Icon name="up" size={18} />
    </button>
  );
}
