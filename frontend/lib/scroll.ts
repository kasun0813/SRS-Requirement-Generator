function behavior(): ScrollBehavior {
  // Some people turn animations off in their computer settings, so jump for them
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth";
}

export function scrollToTop() {
  window.scrollTo({ top: 0, behavior: behavior() });
}

// "start" uses the element's scroll-margin, so the sticky header does not cover it
export function scrollToElement(element: Element | null, block: "start" | "center" = "start") {
  element?.scrollIntoView({ block, behavior: behavior() });
}
