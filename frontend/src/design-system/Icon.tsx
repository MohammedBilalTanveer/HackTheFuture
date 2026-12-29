/** One small stroke icon set (24px grid). Decorative unless a label is given. */

const PATHS = {
  check: "M5 12.5l4.5 4.5L19 7.5",
  x: "M6 6l12 12M18 6L6 18",
  edit: "M4 20h4L19 9l-4-4L4 16v4zM13.5 6.5l4 4",
  undo: "M9 14L4 9l5-5M4 9h10.5a5.5 5.5 0 0 1 0 11H11",
  share:
    "M8.5 13.5l7 3.5M15.5 7l-7 3.5M18 22a3 3 0 1 0 0-6a3 3 0 0 0 0 6zM6 15a3 3 0 1 0 0-6a3 3 0 0 0 0 6zM18 8a3 3 0 1 0 0-6a3 3 0 0 0 0 6z",
  history: "M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5M12 7v5l3 2",
  ripple:
    "M12 13a1 1 0 1 0 0-2a1 1 0 0 0 0 2zM7.8 16.2a6 6 0 0 1 0-8.4M16.2 7.8a6 6 0 0 1 0 8.4M4.9 19.1a10 10 0 0 1 0-14.2M19.1 4.9a10 10 0 0 1 0 14.2",
  doc: "M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5zM14 3v5h5M9 13h6M9 17h6",
  layout: "M4 4h16v16H4zM4 9h16M10 9v11",
  list: "M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01",
  question: "M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01M12 22a10 10 0 1 0 0-20a10 10 0 0 0 0 20z",
  compare: "M8 3v13M8 16l-3-3M8 16l3-3M16 21V8M16 8l-3 3M16 8l3 3",
  spark: "M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z",
  chevron: "M9 6l6 6l-6 6",
  copy: "M9 9h11v11H9zM5 15H4V4h11v1",
  link: "M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1",
  alert: "M12 9v4M12 17h.01M10.3 3.9L2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z",
  info: "M12 22a10 10 0 1 0 0-20a10 10 0 0 0 0 20zM12 16v-4M12 8h.01",
  lock: "M6 11h12v10H6zM8 11V7a4 4 0 0 1 8 0v4",
  clock: "M12 22a10 10 0 1 0 0-20a10 10 0 0 0 0 20zM12 6v6l4 2",
  cube: "M12 2l9 5v10l-9 5l-9-5V7zM12 22V12M21 7l-9 5L3 7",
  graph: "M5 4a2 2 0 1 0 0 4a2 2 0 0 0 0-4zM19 16a2 2 0 1 0 0 4a2 2 0 0 0 0-4zM19 4a2 2 0 1 0 0 4a2 2 0 0 0 0-4zM7 6h10M6.5 7.5l11 9",
  table: "M3 5h18v14H3zM3 10h18M3 15h18M9 5v14",
  plus: "M12 5v14M5 12h14",
  trash: "M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3",
  user: "M20 21a8 8 0 0 0-16 0M12 13a5 5 0 1 0 0-10a5 5 0 0 0 0 10z",
  shield: "M12 22s8-4 8-10V5l-8-3l-8 3v7c0 6 8 10 8 10z",
  save: "M5 3h11l3 3v15H5zM8 3v5h8M8 21v-7h8v7",
  download: "M12 3v12M7 10l5 5l5-5M4 21h16",
  upload: "M12 15V3M7 8l5-5l5 5M4 21h16",
  arrowRight: "M5 12h14M13 6l6 6l-6 6",
  target: "M12 22a10 10 0 1 0 0-20a10 10 0 0 0 0 20zM12 18a6 6 0 1 0 0-12a6 6 0 0 0 0 12zM12 14a2 2 0 1 0 0-4a2 2 0 0 0 0 4z",
  reset: "M4 4v6h6M20 20v-6h-6M5.5 15a7 7 0 0 0 12.3 2.3M18.5 9A7 7 0 0 0 6.2 6.7",
  zoomIn: "M11 18a7 7 0 1 0 0-14a7 7 0 0 0 0 14zM21 21l-4.3-4.3M11 8v6M8 11h6",
  search: "M11 18a7 7 0 1 0 0-14a7 7 0 0 0 0 14zM21 21l-4.3-4.3",
  zoomOut: "M11 18a7 7 0 1 0 0-14a7 7 0 0 0 0 14zM21 21l-4.3-4.3M8 11h6",
} as const;

export type IconName = keyof typeof PATHS;

export function Icon({ name, className = "h-4 w-4", label }: {
  name: IconName;
  className?: string;
  label?: string;
}) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"
      strokeLinejoin="round" className={`shrink-0 ${className}`} role={label ? "img" : undefined}
      aria-label={label} aria-hidden={label ? undefined : true} focusable="false">
      <path d={PATHS[name]} />
    </svg>
  );
}
