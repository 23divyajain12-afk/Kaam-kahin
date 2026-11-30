import React, { useEffect } from 'react';

/**
 * Bottom sheet (24px top radius, Esc closes, backdrop click closes).
 */
export default function Sheet({ open, onClose, title, children }) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center backdrop-blur-sm"
      style={{ background: 'rgba(16, 19, 45, 0.62)' }}
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        className="w-full max-w-[600px] rounded-t-[26px] p-5 pb-8 shadow-2xl max-h-[86vh] overflow-y-auto border-t"
        style={{
          background: 'var(--kagaz)',
          color: 'var(--syahi)',
          borderColor: 'var(--lavender)',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div
          className="w-12 h-1.5 rounded-full mx-auto mb-4"
          style={{ background: 'var(--rekha)' }}
        />
        {title && (
          <div className="flex items-center justify-between gap-3 mb-4">
            <h2 className="font-extrabold" style={{ fontSize: 22, lineHeight: 1.35, color: 'var(--navy)' }}>
              {title}
            </h2>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close"
              className="w-9 h-9 rounded-full flex items-center justify-center font-bold text-lg shrink-0"
              style={{ background: 'var(--chuna)', color: 'var(--dhuan)' }}
            >
              ✕
            </button>
          </div>
        )}
        {children}
      </div>
    </div>
  );
}
