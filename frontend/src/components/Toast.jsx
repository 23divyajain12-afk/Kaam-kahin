import React from 'react';

export default function Toast({ message, actionLabel, onAction }) {
  if (!message) return null;
  return (
    <div
      role="status"
      className="fixed bottom-24 left-1/2 -translate-x-1/2 z-50 w-[calc(100%-32px)] max-w-[520px] px-4 py-3.5 rounded-2xl flex items-center justify-between gap-3 shadow-2xl border"
      style={{
        background: '#10132D',
        color: '#FFFFFF',
        borderColor: 'rgba(174, 184, 255, 0.35)',
      }}
    >
      <span className="text-base font-medium leading-snug">{message}</span>
      {actionLabel && onAction && (
        <button
          type="button"
          onClick={onAction}
          className="font-extrabold underline shrink-0 text-base px-2 py-1 rounded-lg"
          style={{ color: '#FF9F35' }}
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}
