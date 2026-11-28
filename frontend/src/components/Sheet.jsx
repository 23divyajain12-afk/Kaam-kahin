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
      className="fixed inset-0 z-50 flex items-end justify-center"
      style={{ background: 'rgba(21, 26, 46, 0.45)' }}
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        className="w-full max-w-[440px] rounded-t-[24px] p-5 pb-8 shadow-xl max-h-[85vh] overflow-y-auto"
        style={{ background: 'var(--kagaz)', color: 'var(--syahi)' }}
        onClick={(e) => e.stopPropagation()}
      >
        <div
          className="w-10 h-1 rounded-full mx-auto mb-4"
          style={{ background: 'var(--rekha)' }}
        />
        {title && (
          <h2 className="font-bold mb-4" style={{ fontSize: 22, lineHeight: 1.4 }}>
            {title}
          </h2>
        )}
        {children}
      </div>
    </div>
  );
}
