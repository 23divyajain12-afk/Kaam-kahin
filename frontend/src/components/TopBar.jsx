import React from 'react';
import { useNavigate } from 'react-router-dom';

/**
 * 56px top bar with back button and title.
 */
export default function TopBar({ title, backTo, right }) {
  const navigate = useNavigate();

  return (
    <header
      className="h-14 flex items-center justify-between px-4 border-b sticky top-0 z-30"
      style={{ background: 'var(--chuna)', borderColor: 'var(--rekha)' }}
    >
      <div className="flex items-center gap-3">
        {backTo !== false && (
          <button
            type="button"
            aria-label="Back"
            onClick={() => (backTo ? navigate(backTo) : navigate(-1))}
            className="w-12 h-12 flex items-center justify-center rounded-xl text-2xl font-bold -ml-2"
            style={{ color: 'var(--neel)' }}
          >
            ‹
          </button>
        )}
        <h1 className="font-bold truncate" style={{ fontSize: 22, color: 'var(--syahi)' }}>
          {title}
        </h1>
      </div>
      {right && <div>{right}</div>}
    </header>
  );
}
