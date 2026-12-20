import { useState, useRef, useEffect, useCallback, type KeyboardEvent } from 'react';
import { createPortal } from 'react-dom';

/**
 * Reusable dropdown replacing the native <select>. Native selects can't be
 * styled for dark theme (the OS renders the options popup), which is the
 * "glitching" — this fixes it permanently by rendering the options list
 * through a portal to document.body, so z-index/overflow-clipping/
 * positioning issues from parent containers can never happen again. Supports
 * keyboard navigation (arrows/enter/escape), proper placeholder/selected
 * rendering, and recalculates position on scroll/resize so it tracks the
 * trigger correctly on mobile too.
 */
export interface SelectOption {
  value: string;
  label: string;
}

interface SelectProps {
  value: string;
  onChange: (value: string) => void;
  options: SelectOption[];
  placeholder?: string;
  id?: string;
}

export default function Select({ value, onChange, options, placeholder = 'Select...', id }: SelectProps) {
  const [open, setOpen] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState(-1);
  const [coords, setCoords] = useState({ top: 0, left: 0, width: 0 });
  const triggerRef = useRef<HTMLButtonElement>(null);
  const listRef = useRef<HTMLDivElement>(null);

  const selected = options.find((o) => o.value === value);

  const updateCoords = useCallback(() => {
    const rect = triggerRef.current?.getBoundingClientRect();
    if (rect) {
      setCoords({ top: rect.bottom + window.scrollY + 6, left: rect.left + window.scrollX, width: rect.width });
    }
  }, []);

  const openDropdown = () => {
    updateCoords();
    setOpen(true);
    setHighlightedIndex(Math.max(0, options.findIndex((o) => o.value === value)));
  };

  const closeDropdown = () => setOpen(false);

  useEffect(() => {
    if (!open) return;
    const handleReposition = () => updateCoords();
    const handleClickOutside = (e: MouseEvent) => {
      const target = e.target as Node;
      if (
        triggerRef.current && !triggerRef.current.contains(target) &&
        listRef.current && !listRef.current.contains(target)
      ) {
        closeDropdown();
      }
    };
    window.addEventListener('scroll', handleReposition, true);
    window.addEventListener('resize', handleReposition);
    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      window.removeEventListener('scroll', handleReposition, true);
      window.removeEventListener('resize', handleReposition);
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [open, updateCoords]);

  const handleKeyDown = (e: KeyboardEvent<HTMLButtonElement>) => {
    if (!open) {
      if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') {
        e.preventDefault();
        openDropdown();
      }
      return;
    }
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setHighlightedIndex((i) => Math.min(i + 1, options.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setHighlightedIndex((i) => Math.max(i - 1, 0));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (highlightedIndex >= 0 && options[highlightedIndex]) {
        onChange(options[highlightedIndex].value);
        closeDropdown();
        triggerRef.current?.focus();
      }
    } else if (e.key === 'Escape') {
      e.preventDefault();
      closeDropdown();
      triggerRef.current?.focus();
    } else if (e.key === 'Tab') {
      closeDropdown();
    }
  };

  return (
    <>
      <button
        type="button"
        id={id}
        ref={triggerRef}
        className="form-select"
        style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', textAlign: 'left', cursor: 'pointer', width: '100%' }}
        onClick={() => (open ? closeDropdown() : openDropdown())}
        onKeyDown={handleKeyDown}
        aria-haspopup="listbox"
        aria-expanded={open}
      >
        <span style={{ color: selected ? '#ffffff' : 'rgba(196,199,200,0.4)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {selected ? selected.label : placeholder}
        </span>
        <span
          className="material-symbols-outlined"
          style={{ fontSize: 18, color: 'rgba(196,199,200,0.5)', flexShrink: 0, marginLeft: 8, transform: open ? 'rotate(180deg)' : 'none', transition: 'transform 0.15s ease' }}
        >
          expand_more
        </span>
      </button>
      {open && createPortal(
        <div
          ref={listRef}
          role="listbox"
          className="glass-card anim-slide-down"
          style={{
            position: 'absolute', top: coords.top, left: coords.left, width: Math.max(coords.width, 160),
            zIndex: 10000, maxHeight: 260, overflowY: 'auto', padding: '6px 0', borderRadius: 14,
          }}
        >
          {options.map((opt, i) => (
            <div
              key={opt.value}
              role="option"
              aria-selected={opt.value === value}
              onMouseEnter={() => setHighlightedIndex(i)}
              onClick={() => { onChange(opt.value); closeDropdown(); triggerRef.current?.focus(); }}
              style={{
                padding: '11px 16px', cursor: 'pointer', fontSize: 14, fontFamily: 'Manrope,sans-serif',
                color: opt.value === value ? '#ffb77d' : '#ffffff',
                background: i === highlightedIndex ? 'rgba(255,255,255,0.08)' : 'transparent',
              }}
            >
              {opt.label}
            </div>
          ))}
        </div>,
        document.body
      )}
    </>
  );
}
