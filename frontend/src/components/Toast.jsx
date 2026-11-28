import React from 'react';

export default function Toast({ message, actionLabel, onAction }) {
  if (!message) return null;
  return (
    <div
      className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50 w-[calc(100%-40px)] max-w-[400px] px-4 py-3 rounded-[14px] flex items-center justify-between gap-3 shadow-lg"
      style={{ background: 'var(--syahi)', color: 'var(--kagaz)' }}
    >
      <span className="text-base font-medium">{message}</span>
      {actionLabel && onAction && (
        <button
          onClick={onAction}
          className="font-bold underline shrink-0 text-base"
          style={{ color: 'var(--haldi)' }}
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}
