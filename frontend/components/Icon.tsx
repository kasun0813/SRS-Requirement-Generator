const PATHS = {
  arrow: "M19 12H5M11 6l-6 6 6 6",
  check: "M5 12.5l4.5 4.5L19 7.5",
  down: "M7 10l5 5 5-5",
  download: "M12 4v11M7 11l5 5 5-5M5 20h14",
  edit: "M4 20l1-4L16 5l3 3L8 19z",
  external: "M14 5h5v5M19 5l-8 8M18 14v5H5V6h5",
  image: "M4 5h16v14H4zM4 16l5-5 4 4 2-2 5 5",
  lock: "M6 11h12v9H6zM9 11V8a3 3 0 016 0v3",
  moon: "M20 14A8 8 0 1110 4a6.5 6.5 0 0010 10z",
  plus: "M12 5v14M5 12h14",
  print: "M7 9V4h10v5M7 17H4v-7h16v7h-3M7 14h10v6H7z",
  redo: "M5 12a7 7 0 107-7H7M10 2L7 5l3 3",
  sun: "M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6L19 19M5 19l1.4-1.4M17.6 6.4L19 5",
  up: "M12 19V6M6 12l6-6 6 6",
  upload: "M12 16V5M7 9l5-5 5 5M5 20h14",
};

export type IconName = keyof typeof PATHS;

export default function Icon({ name, size = 16 }: { name: IconName; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className="shrink-0"
    >
      <path d={PATHS[name]} />
    </svg>
  );
}
