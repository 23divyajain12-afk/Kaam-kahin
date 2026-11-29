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
  const [toast, setToast] = useState('');

  useEffect(() => {
    apiFetch(`/api/location/search?q=${encodeURIComponent(query)}`)
      .then((d) => setResults(d.results || []))
      .catch(() => {});
  }, [query]);

  const handleDetect = () => {
    setNotice('');
    if (!navigator.geolocation) {
      setNotice(t('locationDenied', lang));
      return;
    }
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
        }
      },
      () => {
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
    const endpoint = role === 'employer' ? '/api/employers/profile' : '/api/workers/profile';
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
  };

  return (
    <div className="min-h-screen flex flex-col font-mukta pb-24" style={{ background: 'var(--chuna)', maxWidth: 440, margin: '0 auto' }}>
      <TopBar title={t('locationTitle', lang)} />

      <div className="p-5 space-y-5">
        <button
          type="button"
          onClick={handleDetect}
          className="w-full rounded-[14px] font-bold text-lg border-2"
          style={{ minHeight: 56, background: 'var(--kagaz)', borderColor: 'var(--neel)', color: 'var(--neel)' }}
        >
          📍 {t('detectLocation', lang)}
        </button>

        {notice && (
          <p className="text-base font-medium" style={{ color: 'var(--dhuan)' }}>
            {notice}
          </p>
        )}

        <div>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t('searchArea', lang)}
            className="w-full rounded-[12px] border-2 px-3 py-3 text-lg"
            style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)', color: 'var(--syahi)' }}
          />
          <div className="mt-2 flex flex-wrap gap-2">
            {results.slice(0, 6).map((item) => (
              <button
                key={`${item.area}-${item.city}`}
                type="button"
                onClick={() => handlePickArea(item)}
                className="px-3 py-2 rounded-full text-base font-medium border"
                style={{
                  background: area === item.area ? 'var(--neel)' : 'var(--kagaz)',
                  color: area === item.area ? 'var(--kagaz)' : 'var(--syahi)',
                  borderColor: 'var(--rekha)',
                }}
              >
                {item.area}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block font-bold mb-1 text-lg" style={{ color: 'var(--syahi)' }}>
              {t('areaLabel', lang)}
            </label>
            <input
              type="text"
              value={area}
              onChange={(e) => setArea(e.target.value)}
              required
              className="w-full rounded-[12px] border-2 px-3 py-3 text-lg"
              style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)', color: 'var(--syahi)' }}
            />
          </div>

          <div>
            <label className="block font-bold mb-1 text-lg" style={{ color: 'var(--syahi)' }}>
              {t('cityLabel', lang)}
            </label>
            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="w-full rounded-[12px] border-2 px-3 py-3 text-lg"
              style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)', color: 'var(--syahi)' }}
            />
          </div>

          <button
            type="submit"
            className="w-full rounded-[14px] font-bold text-xl"
            style={{ minHeight: 64, background: 'var(--neel)', color: 'var(--kagaz)' }}
          >
            {t('save', lang)}
          </button>
        </form>
      </div>

      <Toast message={toast} />
    </div>
  );
}
