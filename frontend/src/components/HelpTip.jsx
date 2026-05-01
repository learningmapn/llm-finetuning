import { useState } from 'react';

/**
 * Small (?) icon with a hover tooltip. Used inline next to form labels
 * to give a 1-line explanation without sending the user to the docs page.
 */
export default function HelpTip({ text }) {
  const [open, setOpen] = useState(false);
  if (!text) return null;
  return (
    <span
      className="relative ml-1 inline-flex"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
    >
      <button
        type="button"
        tabIndex={0}
        aria-label="help"
        className="grid h-4 w-4 place-items-center rounded-full border border-white/15 bg-ink-800/80 text-[10px] font-mono text-slate-400 hover:border-accent-500/60 hover:text-accent-200"
      >
        ?
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute bottom-full left-1/2 z-30 mb-2 w-64 -translate-x-1/2 rounded-lg border border-white/10 bg-ink-900/95 px-3 py-2 text-[11px] leading-relaxed text-slate-200 shadow-glow backdrop-blur-xl"
        >
          {text}
          <span className="absolute -bottom-1 left-1/2 h-2 w-2 -translate-x-1/2 rotate-45 border-b border-r border-white/10 bg-ink-900/95" />
        </span>
      )}
    </span>
  );
}
