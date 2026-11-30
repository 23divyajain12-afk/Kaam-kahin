import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';
import Toast from '../../components/Toast';

export default function LocationPage() {
  const { lang } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const role = params.get('role') || 'worker';

  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [area, setArea] = useState('');
  const [city, setCity] = useState('Pune');
  const [coords, setCoords] = useState({ lat: null, lng: null });
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [detecting, setDetecting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState('');

  useEffect(() => {
    apiFetch(`/api/location/search?q=${encodeURIComponent(query)}`)
      .then((d) => setResults(d.results || []))
      .catch(() => {});
  }, [query]);

  const handleDetect = () => {
    setNotice('');
    setError('');
    if (!navigator.geolocation) {
      setNotice(t('locationDenied', lang));
      return;
    }
    setDetecting(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const { latitude, longitude } = pos.coords;
        setCoords({ lat: latitude, lng: longitude });
        try {
          const rev = await apiFetch('/api/location/reverse', {
            method: 'POST',
            body: JSON.stringify({ lat: latitude, lng: longitude }),
          });
          if (rev.area) setArea(rev.area);
          if (rev.city) setCity(rev.city);
          if (rev.source === 'manual_required') {
            setNotice(t('locationDenied', lang));
          }
        } catch {
          setNotice(t('locationDenied', lang));
        } finally {
          setDetecting(false);
        }
      },
      () => {
        setDetecting(false);
        setNotice(t('locationDenied', lang));
      }
    );
  };

  const handlePickArea = (item) => {
    setArea(item.area);
    setCity(item.city);
    setCoords({ lat: item.lat, lng: item.lng });
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    const endpoint = role === 'employer' ? '/api/employers/profile' : '/api/workers/profile';
    try {
      await apiFetch(endpoint, {
        method: 'PUT',
        body: JSON.stringify({
          area: area.trim(),
          city: city.trim(),
          lat: coords.lat,
          lng: coords.lng,
        }),
      });
      setToast(t('saved', lang));
      setTimeout(() => {
        navigate(role === 'employer' ? '/employer/profile' : '/worker/profile', { replace: true });
      }, 600);
    } catch (err) {
      setError(err.message);
      setToast(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="kk-light-backdrop font-mukta">
      <div className="kk-shell pb-32">
        <TopBar title={t('locationTitle', lang)} />

        <div className="p-5 space-y-5 flex-1">
          {/* GPS Detect Card */}
          <div className="kk-hero-card p-5 space-y-3">
            <div className="flex items-center gap-3">
              <span className="w-12 h-12 rounded-2xl flex items-center justify-center text-2xl shrink-0" style={{ background: 'rgba(174, 184, 255, 0.16)' }}>
                📍
              </span>
              <div>
                <h2 className="font-extrabold text-xl text-white">{t('locationTitle', lang)}</h2>
                <p className="text-xs font-medium" style={{ color: '#AEB8FF' }}>
                  {t('searchArea', lang)}
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={handleDetect}
              disabled={detecting}
              className="w-full kk-btn-orange text-lg flex items-center justify-center gap-2 disabled:opacity-60"
              style={{ minHeight: 56 }}
            >
              <span>{detecting ? '⏳' : '🛰️'}</span>
              <span>{detecting ? '…' : t('detectLocation', lang)}</span>
            </button>
          </div>

          {notice && (
            <p className="rounded-2xl p-3.5 text-sm font-semibold border" style={{ background: '#FFF9EE', borderColor: '#FF9F35', color: '#7A4400' }}>
              {notice}
            </p>
          )}

          {error && (
            <p role="alert" className="worker-error text-sm">
              {error}
            </p>
          )}

          {/* Area Search & Quick Chips */}
          <div className="kk-card p-4 space-y-3">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t('searchArea', lang)}
              className="kk-input"
            />
            {results.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {results.slice(0, 6).map((item) => {
                  const selected = area === item.area;
                  return (
                    <button
                      key={`${item.area}-${item.city}`}
                      type="button"
                      onClick={() => handlePickArea(item)}
                      className="px-3.5 py-2 rounded-full text-sm font-bold border-2 transition-all"
                      style={{
                        background: selected ? 'var(--navy)' : 'var(--chuna)',
                        color: selected ? '#FFFFFF' : 'var(--navy)',
                        borderColor: selected ? '#FF9F35' : 'var(--rekha)',
                      }}
                    >
                      {item.area}
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Manual Area/City Form */}
          <form onSubmit={handleSave} className="kk-card p-5 space-y-4">
            <div>
              <label className="block font-bold mb-1.5 text-base" style={{ color: 'var(--navy)' }}>
                {t('areaLabel', lang)}
              </label>
              <input
                type="text"
                value={area}
                onChange={(e) => setArea(e.target.value)}
                required
                className="kk-input"
              />
            </div>

            <div>
              <label className="block font-bold mb-1.5 text-base" style={{ color: 'var(--navy)' }}>
                {t('cityLabel', lang)}
              </label>
              <input
                type="text"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                className="kk-input"
              />
            </div>

            <button
              type="submit"
              disabled={saving}
              className="w-full kk-btn-orange text-xl disabled:opacity-60"
              style={{ minHeight: 60 }}
            >
              {saving ? '…' : t('save', lang)}
            </button>
          </form>
        </div>

        <Toast message={toast} />
      </div>
    </div>
  );
}
