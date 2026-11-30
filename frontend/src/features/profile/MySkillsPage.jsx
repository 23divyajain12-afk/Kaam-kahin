import React, { useEffect, useState, useRef } from 'react';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';
import Sheet from '../../components/Sheet';
import Toast from '../../components/Toast';

const EXTRA_COPY = {
  hi: {
    primaryBadge: '★ मुख्य हुनर',
    loading: 'हुनर लोड हो रहे हैं…',
    noMoreSkills: 'जोड़ने के लिए और हुनर उपलब्ध नहीं हैं।',
  },
  mr: {
    primaryBadge: '★ मुख्य कौशल्य',
    loading: 'कौशल्ये लोड होत आहेत…',
    noMoreSkills: 'जोडण्यासाठी आणखी कौशल्ये उपलब्ध नाहीत.',
  },
  en: {
    primaryBadge: '★ Primary Skill',
    loading: 'Loading skills…',
    noMoreSkills: 'No more skills available.',
  },
};

export default function MySkillsPage() {
  const { lang } = useAuth();
  const extra = EXTRA_COPY[lang] || EXTRA_COPY.en;

  const [skills, setSkills] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [addOpen, setAddOpen] = useState(false);
  const [selectedCatalogSkill, setSelectedCatalogSkill] = useState(null);
  const [years, setYears] = useState(1);
  const [customLabel, setCustomLabel] = useState('');
  const [toast, setToast] = useState({ msg: '', undoPayload: null });

  const timerRef = useRef(null);

  const skillName = (s) => s[`name_${lang}`] || s.name_en;

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    Promise.all([
      apiFetch('/api/workers/skills'),
      apiFetch('/api/skills'),
    ])
      .then(([mineRes, catalogRes]) => {
        if (!active) return;
        setSkills(mineRes.skills || []);
        setCatalog(catalogRes.skills || []);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, []);

  const showToast = (msg, undoPayload = null) => {
    if (timerRef.current) clearTimeout(timerRef.current);

    setToast({ msg, undoPayload });

    timerRef.current = setTimeout(
      () => setToast({ msg: '', undoPayload: null }),
      6000
    );
  };

  const handleSetPrimary = async (skillId) => {
    setError('');
    try {
      const res = await apiFetch(`/api/workers/skills/${skillId}`, {
        method: 'PATCH',
        body: JSON.stringify({ is_primary: true }),
      });

      setSkills(res.skills);
    } catch (err) {
      setError(err.message);
      showToast(err.message);
    }
  };

  const handleRemove = async (skill) => {
    const previous = [...skills];
    setError('');

    try {
      const res = await apiFetch(
        `/api/workers/skills/${skill.skill_id}`,
        { method: 'DELETE' }
      );

      setSkills(res.skills);
      showToast(t('skillRemovedUndo', lang), previous);
    } catch (err) {
      setError(err.message);
      showToast(err.message);
    }
  };

  const handleUndo = async () => {
    if (!toast.undoPayload) return;
    setError('');

    try {
      const payload = toast.undoPayload.map((s) => ({
        skill_id: s.skill_id,
        custom_label: s.custom_label,
        years: s.years,
        is_primary: s.is_primary,
      }));

      const res = await apiFetch('/api/workers/skills', {
        method: 'PUT',
        body: JSON.stringify(payload),
      });

      setSkills(res.skills);
      setToast({ msg: '', undoPayload: null });
    } catch (err) {
      setError(err.message);
      showToast(err.message);
    }
  };

  const handleConfirmAdd = async () => {
    if (!selectedCatalogSkill || saving) return;
    setSaving(true);
    setError('');

    try {
      const nextList = [
        ...skills.map((s) => ({
          skill_id: s.skill_id,
          custom_label: s.custom_label,
          years: s.years,
          is_primary: s.is_primary,
        })),
        {
          skill_id: selectedCatalogSkill.id,
          custom_label:
            selectedCatalogSkill.slug === 'other'
              ? customLabel.trim() || null
              : null,
          years,
          is_primary: skills.length === 0,
        },
      ];

      const res = await apiFetch('/api/workers/skills', {
        method: 'PUT',
        body: JSON.stringify(nextList),
      });

      setSkills(res.skills);
      setAddOpen(false);
      setSelectedCatalogSkill(null);
      setYears(1);
      setCustomLabel('');
      showToast(t('skillAdded', lang));
    } catch (err) {
      setError(err.message);
      showToast(err.message);
    } finally {
      setSaving(false);
    }
  };

  const currentIds = new Set(skills.map((s) => s.skill_id));
  const availableToAdd = catalog.filter((c) => !currentIds.has(c.id));

  const cardStyle = {
    background: 'var(--kagaz)',
    borderRadius: '18px',
    border: '1px solid var(--rekha)',
    boxShadow: '0 6px 20px rgba(0,0,0,0.18)',
  };

  return (
    <div className="kk-dark-backdrop font-mukta">
      <div className="kk-shell pb-32">
        <TopBar title={t('mySkills', lang)} backTo="/worker/profile" />

        <div className="px-5 py-6 space-y-5 flex-1">
          {/* Intro */}
          <div className="text-center mb-3">
            <div style={{ fontSize: '40px', marginBottom: '8px' }} aria-hidden="true">
              🛠️
            </div>

            <h2
              className="text-2xl font-extrabold"
              style={{ color: '#FFFFFF' }}
            >
              {t('mySkills', lang)}
            </h2>

            <p
              className="text-sm mt-2"
              style={{ color: '#AEB8FF' }}
            >
              {t('skillsNote', lang)}
            </p>
          </div>

          {error && (
            <p
              role="alert"
              className="text-sm font-semibold p-3.5 rounded-2xl"
              style={{
                color: '#FFD4D4',
                background: 'rgba(201, 59, 59, 0.25)',
                border: '1px solid rgba(255, 133, 133, 0.6)',
              }}
            >
              {error}
            </p>
          )}

          {/* Loading state */}
          {loading ? (
            <div
              className="text-center p-8 rounded-2xl"
              style={{
                background: 'rgba(255,255,255,0.07)',
                border: '1px solid rgba(174,184,255,0.2)',
              }}
            >
              <div className="text-3xl mb-2" aria-hidden="true">⏳</div>
              <p className="text-base font-medium" style={{ color: '#AEB8FF' }}>
                {extra.loading}
              </p>
            </div>
          ) : (
            /* Skills list */
            <div className="space-y-3">
              {skills.map((s) => (
                <div
                  key={s.skill_id}
                  className="p-4 transition-all duration-200"
                  style={{
                    ...cardStyle,
                    borderLeft: s.is_primary
                      ? '5px solid #FF9F35'
                      : '5px solid #AEB8FF',
                  }}
                >
                  <div className="flex items-center justify-between gap-3">
                    <button
                      type="button"
                      onClick={() => handleSetPrimary(s.skill_id)}
                      className="flex items-center gap-3 text-left flex-1 min-w-0"
                      aria-label="Primary skill"
                    >
                      <span
                        className="text-2xl shrink-0"
                        style={{
                          color: s.is_primary ? '#FF9F35' : '#B4B9D1',
                        }}
                      >
                        ★
                      </span>

                      <div className="min-w-0">
                        <div
                          className="font-extrabold text-lg break-words"
                          style={{ color: 'var(--navy)' }}
                        >
                          {s.custom_label || skillName(s)}
                        </div>

                        <div
                          className="text-sm mt-0.5 font-medium"
                          style={{ color: 'var(--dhuan)' }}
                        >
                          {s.years} {t('yearsExp', lang)}
                        </div>

                        {s.is_primary && (
                          <span
                            className="inline-block mt-2 px-3 py-0.5 rounded-full text-xs font-extrabold"
                            style={{
                              background: '#FFF1D6',
                              color: '#9A5700',
                            }}
                          >
                            {extra.primaryBadge}
                          </span>
                        )}
                      </div>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleRemove(s)}
                      aria-label="Remove skill"
                      className="w-11 h-11 rounded-xl flex items-center justify-center text-lg font-bold shrink-0 transition-transform active:scale-95"
                      style={{
                        background: 'var(--laal-soft)',
                        color: 'var(--laal)',
                      }}
                    >
                      ✕
                    </button>
                  </div>
                </div>
              ))}

              {skills.length === 0 && (
                <div
                  className="text-center p-7 rounded-2xl"
                  style={{
                    background: 'rgba(255,255,255,0.08)',
                    border: '1.5px dashed rgba(174,184,255,0.45)',
                  }}
                >
                  <div style={{ fontSize: '38px' }} aria-hidden="true">💼</div>

                  <p
                    className="text-base font-bold mt-3"
                    style={{ color: '#FFFFFF' }}
                  >
                    {t('minOneSkill', lang)}
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Add Skill */}
          <button
            type="button"
            onClick={() => setAddOpen(true)}
            disabled={loading}
            className="w-full kk-btn-orange text-xl disabled:opacity-60"
            style={{ minHeight: '62px' }}
          >
            {t('addSkill', lang)}
          </button>

          <p
            className="text-sm text-center leading-relaxed"
            style={{ color: '#AEB8FF' }}
          >
            {t('skillsNote', lang)}
          </p>
        </div>

        {/* Add Skill Sheet */}
        <Sheet
          open={addOpen}
          onClose={() => {
            setAddOpen(false);
            setSelectedCatalogSkill(null);
          }}
          title={t('addSkill', lang)}
        >
          {!selectedCatalogSkill ? (
            <div className="grid grid-cols-2 gap-3">
              {availableToAdd.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setSelectedCatalogSkill(item)}
                  className="p-4 rounded-2xl border-2 text-left font-bold text-base sm:text-lg transition-all hover:shadow-md hover:border-[#FF9F35]"
                  style={{
                    borderColor: 'var(--rekha)',
                    color: 'var(--navy)',
                    background: 'var(--chuna)',
                    minHeight: '72px',
                  }}
                >
                  {skillName(item)}
                </button>
              ))}

              {availableToAdd.length === 0 && (
                <p
                  className="col-span-2 text-center p-4 font-medium"
                  style={{ color: 'var(--dhuan)' }}
                >
                  {extra.noMoreSkills}
                </p>
              )}
            </div>
          ) : (
            <div className="space-y-5">
              <div
                className="p-4 rounded-2xl font-extrabold text-xl flex items-center justify-between gap-2"
                style={{
                  background: '#FFF1D6',
                  color: '#7A4400',
                }}
              >
                <span>{skillName(selectedCatalogSkill)}</span>
                <button
                  type="button"
                  onClick={() => setSelectedCatalogSkill(null)}
                  className="text-sm underline font-bold"
                >
                  ←
                </button>
              </div>

              {selectedCatalogSkill.slug === 'other' && (
                <input
                  type="text"
                  value={customLabel}
                  onChange={(e) => setCustomLabel(e.target.value)}
                  placeholder={t('customSkillLabel', lang)}
                  className="kk-input"
                />
              )}

              {/* Experience */}
              <div>
                <label
                  className="block font-bold mb-3 text-lg text-center"
                  style={{ color: 'var(--navy)' }}
                >
                  {t('experienceYears', lang)}
                </label>

                <div className="flex items-center justify-center gap-6">
                  <button
                    type="button"
                    onClick={() => setYears(Math.max(0, years - 1))}
                    className="w-12 h-12 rounded-xl border-2 font-bold text-2xl transition-colors hover:bg-gray-100"
                    style={{
                      borderColor: 'var(--rekha)',
                      color: 'var(--navy)',
                      background: 'var(--kagaz)',
                    }}
                  >
                    −
                  </button>

                  <span
                    className="font-extrabold text-3xl w-12 text-center tabular-nums"
                    style={{ color: 'var(--navy)' }}
                  >
                    {years}
                  </span>

                  <button
                    type="button"
                    onClick={() => setYears(years + 1)}
                    className="w-12 h-12 rounded-xl border-2 font-bold text-2xl transition-colors hover:bg-gray-100"
                    style={{
                      borderColor: 'var(--rekha)',
                      color: 'var(--navy)',
                      background: 'var(--kagaz)',
                    }}
                  >
                    +
                  </button>
                </div>
              </div>

              {/* Save */}
              <button
                type="button"
                disabled={saving}
                onClick={handleConfirmAdd}
                className="w-full kk-btn-orange text-xl disabled:opacity-60"
                style={{ minHeight: '60px' }}
              >
                {saving ? '…' : `${t('save', lang)} →`}
              </button>
            </div>
          )}
        </Sheet>

        <Toast
          message={toast.msg}
          actionLabel={toast.undoPayload ? t('undo', lang) : undefined}
          onAction={toast.undoPayload ? handleUndo : undefined}
        />
      </div>
    </div>
  );
}
