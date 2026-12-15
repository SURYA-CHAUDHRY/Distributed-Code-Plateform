import { useCallback, useEffect, useRef, useState } from "react";
import {
  LANGUAGES,
  getLanguage,
  type LanguageId,
} from "../languages";

interface LanguageSelectorProps {
  value: LanguageId;
  onChange: (language: LanguageId) => void;
  disabled?: boolean;
}

export function LanguageSelector({
  value,
  onChange,
  disabled = false,
}: LanguageSelectorProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const selected = getLanguage(value);

  const close = useCallback(() => setOpen(false), []);

  // Close on click outside / Escape — only while open.
  useEffect(() => {
    if (!open) return;

    const onPointerDown = (e: PointerEvent) => {
      if (!rootRef.current?.contains(e.target as Node)) close();
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        close();
        triggerRef.current?.focus();
      }
    };

    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open, close]);

  const focusOption = (index: number) => {
    requestAnimationFrame(() => {
      const items =
        rootRef.current?.querySelectorAll<HTMLButtonElement>(
          "[data-lang-option]",
        );
      items?.[index]?.focus();
    });
  };

  const handleSelect = (id: LanguageId) => {
    onChange(id);
    close();
    triggerRef.current?.focus();
  };

  const handleTriggerKeyDown = (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    if (!open) setOpen(true);
    const current = LANGUAGES.findIndex((l) => l.id === value);
    focusOption(
      e.key === "ArrowDown"
        ? Math.min(current + 1, LANGUAGES.length - 1)
        : Math.max(current - 1, 0),
    );
  };

  const handleOptionKeyDown = (e: React.KeyboardEvent, index: number) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const last = LANGUAGES.length - 1;
    const next =
      e.key === "ArrowDown" ? Math.min(index + 1, last) : Math.max(index - 1, 0);
    rootRef.current
      ?.querySelectorAll<HTMLButtonElement>("[data-lang-option]")
      ?.[next]?.focus();
  };

  return (
    <div
      ref={rootRef}
      className="relative shrink-0"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node)) close();
      }}
    >
      <button
        ref={triggerRef}
        type="button"
        aria-label="Select language"
        aria-haspopup="listbox"
        aria-expanded={open}
        disabled={disabled}
        onClick={() => setOpen((v) => !v)}
        onKeyDown={handleTriggerKeyDown}
        className="flex h-9 w-36 items-center justify-between gap-2 rounded-lg border border-surface-border bg-surface-raised pl-3 pr-2.5 text-sm leading-none text-slate-200 transition-colors hover:border-surface-borderStrong focus:outline-none focus-visible:ring-2 focus-visible:ring-accent disabled:cursor-not-allowed disabled:opacity-50"
      >
        <span className="truncate">{selected.label}</span>
        <svg
          aria-hidden
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          className={`pointer-events-none h-4 w-4 shrink-0 text-slate-400 transition-transform duration-150 ${
            open ? "rotate-180" : ""
          }`}
        >
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>

      {/* Menu is only mounted while open — no hidden DOM when closed. */}
      {open && !disabled && (
        <ul
          role="listbox"
          aria-label="Language"
          className="absolute left-0 top-[calc(100%+6px)] z-50 w-full overflow-hidden rounded-lg border border-surface-border bg-surface-raised py-1 shadow-xl shadow-black/50"
        >
          {LANGUAGES.map((lang, i) => {
            const isSelected = lang.id === value;
            return (
              <li key={lang.id}>
                <button
                  data-lang-option
                  type="button"
                  role="option"
                  aria-selected={isSelected}
                  onClick={() => handleSelect(lang.id)}
                  onKeyDown={(e) => handleOptionKeyDown(e, i)}
                  className={`flex h-9 w-full items-center justify-start px-3 text-sm leading-none transition-colors focus:outline-none focus-visible:bg-white/10 ${
                    isSelected
                      ? "bg-accent/15 font-medium text-white"
                      : "text-slate-300 hover:bg-white/5 hover:text-white"
                  }`}
                >
                  {lang.label}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
