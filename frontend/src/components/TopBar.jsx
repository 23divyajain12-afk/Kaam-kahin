import React from 'react';
import { useNavigate } from 'react-router-dom';

/**
 * 60px sticky top bar with back button, title, and optional right slot.
 */
export default function TopBar({ title, backTo, right }) {
  const navigate = useNavigate();

  return (
    <header
      className="h-[60px] flex items-center justify-between px-4 sticky top-0 z-30 border-b shrink-0"
      style={{
        background: 'linear-gradient(90deg, #10132D 0%, #191B3D 100%)',
        borderColor: 'rgba(174, 184, 255, 0.16)',
        boxShadow: '0 4px 16px rgba(16, 19, 45, 0.18)',
      }}
    >
      <div className="flex items-center gap-3 min-w-0">
        {backTo !== false && (
          <button
            type="button"
            aria-label="Back"
            onClick={() => (backTo ? navigate(backTo) : navigate(-1))}
            className="w-10 h-10 flex items-center justify-center rounded-xl text-2xl font-bold shrink-0 transition-colors hover:bg-white/15 active:scale-95"
            style={{
              background: 'rgba(174, 184, 255, 0.14)',
              color: '#FFFFFF',
            }}
          >
            ‹
          </button>
        )}
        <h1
          className="font-extrabold truncate tracking-tight"
          style={{ fontSize: 21, color: '#FFFFFF' }}
        >
          {title}
        </h1>
      </div>
      {right && <div className="shrink-0 ml-2">{right}</div>}
    </header>
  );
}
