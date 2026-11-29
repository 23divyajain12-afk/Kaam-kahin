import React, { useEffect, useState, useRef } from 'react';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';
import Sheet from '../../components/Sheet';
import Toast from '../../components/Toast';

export default function MySkillsPage() {
  const { lang } = useAuth();
  const [skills, setSkills] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [addOpen, setAddOpen] = useState(false);
  const [selectedCatalogSkill, setSelectedCatalogSkill] = useState(null);
  const [years, setYears] = useState(1);
  const [customLabel, setCustomLabel] = useState('');
  const [toast, setToast] = useState({ msg: '', undoPayload: null });
  const timerRef = useRef(null);

  const skillName = (s) => s[`name_${lang}`] || s.name_en;

  useEffect(() => {
    apiFetch('/api/workers/skills').then((d) => setSkills(d.skills || [])).catch(() => {});
    apiFetch('/api/skills').then((d) => setCatalog(d.skills || [])).catch(() => {});
  }, []);

  const showToast = (msg, undoPayload = null) => {
    if (timerRef.current) clearTimeout(timerRef.current);
    setToast({ msg, undoPayload });
    timerRef.current = setTimeout(() => setToast({ msg: '', undoPayload: null }), 6000);
  };

  const handleSetPrimary = async (skillId) => {
    const res = await apiFetch(`/api/workers/skills/${skillId}`, {
      method: 'PATCH',
      body: JSON.stringify({ is_primary: true }),
    });
    setSkills(res.skills);
  };

  const handleRemove = async (skill) => {
    const previous = [...skills];
    try {
      const res = await apiFetch(`/api/workers/skills/${skill.skill_id}`, { method: 'DELETE' });
      setSkills(res.skills);
      showToast(t('skillRemovedUndo', lang), previous);
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleUndo = async () => {
    if (!toast.undoPayload) return;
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
  };

  const handleConfirmAdd = async () => {
    if (!selectedCatalogSkill) return;
    const nextList = [
      ...skills.map((s) => ({
        skill_id: s.skill_id,
        custom_label: s.custom_label,
        years: s.years,
        is_primary: s.is_primary,
      })),
      {
        skill_id: selectedCatalogSkill.id,
        custom_label: selectedCatalogSkill.slug === 'other' ? customLabel.trim() || null : null,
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
  };

  const currentIds = new Set(skills.map((s) => s.skill_id));
  const availableToAdd = catalog.filter((c) => !currentIds.has(c.id));

  return (
    <div className="min-h-screen flex flex-col font-mukta pb-24" style={{ background: 'var(--chuna)', maxWidth: 440, margin: '0 auto' }}>
      <TopBar title={t('mySkills', lang)} backTo="/worker/profile" />

      <div className="p-5 space-y-5">
        {/* Ruled list of skills */}
        <div className="divide-y rounded-[14px] border" style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}>
          {skills.map((s) => (
            <div key={s.skill_id} className="flex items-center justify-between px-4 py-3 min-h-[56px]">
              <button
                type="button"
                onClick={() => handleSetPrimary(s.skill_id)}
                className="flex items-center gap-3 text-left flex-1"
                aria-label="Primary skill"
              >
                <span className="text-xl" style={{ color: s.is_primary ? 'var(--haldi)' : 'var(--rekha)' }}>
                  ★
                </span>
                <div>
                  <div className="font-bold text-lg" style={{ color: 'var(--syahi)' }}>
                    {s.custom_label || skillName(s)}
                  </div>
                  <div className="text-base" style={{ color: 'var(--dhuan)' }}>
                    {s.years} {t('yearsExp', lang)}
                  </div>
                </div>
              </button>

              <button
                type="button"
                onClick={() => handleRemove(s)}
                aria-label="Remove skill"
                className="w-12 h-12 flex items-center justify-center text-xl font-bold"
                style={{ color: 'var(--dhuan)' }}
              >
                ✕
              </button>
            </div>
          ))}
          {skills.length === 0 && (
            <div className="p-4 text-base" style={{ color: 'var(--dhuan)' }}>
              {t('minOneSkill', lang)}
            </div>
          )}
        </div>

        <button
          onClick={() => setAddOpen(true)}
          className="w-full rounded-[14px] font-bold text-xl"
          style={{ minHeight: 64, background: 'var(--neel)', color: 'var(--kagaz)' }}
        >
          {t('addSkill', lang)}
        </button>

        <p className="text-base leading-relaxed" style={{ color: 'var(--dhuan)' }}>
          {t('skillsNote', lang)}
        </p>
      </div>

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
                onClick={() => setSelectedCatalogSkill(item)}
                className="p-4 rounded-[14px] border-2 text-left font-bold text-lg"
                style={{ borderColor: 'var(--rekha)', color: 'var(--syahi)', minHeight: 64 }}
              >
                {skillName(item)}
              </button>
            ))}
          </div>
        ) : (
          <div className="space-y-4">
            <div className="font-bold text-xl" style={{ color: 'var(--neel)' }}>
              {skillName(selectedCatalogSkill)}
            </div>

            {selectedCatalogSkill.slug === 'other' && (
              <input
                type="text"
                value={customLabel}
                onChange={(e) => setCustomLabel(e.target.value)}
                placeholder={t('customSkillLabel', lang)}
                className="w-full rounded-[12px] border-2 px-3 py-3 text-lg"
                style={{ borderColor: 'var(--rekha)' }}
              />
            )}

            <div>
              <label className="block font-bold mb-2 text-lg">{t('experienceYears', lang)}</label>
              <div className="flex items-center gap-4">
                <button
                  type="button"
                  onClick={() => setYears(Math.max(0, years - 1))}
                  className="w-12 h-12 rounded-[12px] border-2 font-bold text-2xl"
                  style={{ borderColor: 'var(--rekha)' }}
                >
                  −
                </button>
                <span className="font-extrabold text-2xl w-12 text-center">{years}</span>
                <button
                  type="button"
                  onClick={() => setYears(years + 1)}
                  className="w-12 h-12 rounded-[12px] border-2 font-bold text-2xl"
                  style={{ borderColor: 'var(--rekha)' }}
                >
                  +
                </button>
              </div>
            </div>

            <button
              onClick={handleConfirmAdd}
              className="w-full rounded-[14px] font-bold text-xl"
              style={{ minHeight: 64, background: 'var(--neel)', color: 'var(--kagaz)' }}
            >
              {t('save', lang)}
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
  );
}
