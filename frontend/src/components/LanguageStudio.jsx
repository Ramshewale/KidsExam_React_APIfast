import { useState, useEffect } from 'react';
import axiosClient from '../api/axiosClient';

export default function LanguageStudio({
  student,
  onLearnWords,
  onOpenDueReview,
  onOpenGrammarLesson,
  onStartQuiz,
}) {
  const [catalog, setCatalog] = useState([]);
  const [selectedLangCode, setSelectedLangCode] = useState(null);
  const [loading, setLoading] = useState(true);
  const [lockedModal, setLockedModal] = useState(null);

  useEffect(() => {
    let active = true;
    const loadCatalog = async () => {
      const q = student?.id ? `?student_id=${student.id}` : '';
      try {
        const res = await axiosClient.get(`/languages/catalog${q}`);
        if (active) {
          setCatalog(Array.isArray(res.data) ? res.data : []);
        }
      } catch (err) {
        console.error('Failed to load language catalog:', err);
        if (active) setCatalog([]);
      } finally {
        if (active) setLoading(false);
      }
    };
    loadCatalog();
    return () => {
      active = false;
    };
  }, [student?.id]);

  if (loading) {
    return (
      <div style={{ background: 'var(--bg-card)', borderRadius: 'var(--card-radius)', border: '1px solid var(--border-color)', padding: '3rem', textAlign: 'center' }}>
        <p style={{ color: 'var(--color-text-secondary)', margin: 0 }}>Loading Language Studio...</p>
      </div>
    );
  }

  if (catalog.length === 0) {
    return (
      <div style={{ background: 'var(--bg-card)', borderRadius: 'var(--card-radius)', border: '1px solid var(--border-color)', padding: '3rem', textAlign: 'center' }}>
        <p style={{ color: 'var(--color-text-secondary)', margin: 0 }}>
          No languages published yet. Ask your Admin to seed or publish language tracks!
        </p>
      </div>
    );
  }

  const selectedTrack = catalog.find((l) => l.language_code === selectedLangCode);

  if (!selectedTrack) {
    return (
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', flexWrap: 'wrap', gap: '10px' }}>
          <div>
            <h3 style={{ margin: 0, fontSize: '1.25rem', color: 'var(--color-text-dark)' }}>
              Choose a Language to Learn
            </h3>
            <p style={{ margin: '4px 0 0 0', fontSize: '0.9rem', color: 'var(--color-text-secondary)' }}>
              Build vocabulary with flashcards + spaced repetition and master grammar rules step by step.
            </p>
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '1.25rem' }}>
          {catalog.map((lang) => {
            const pct = lang.total_words > 0 ? Math.round((lang.mastered_words / lang.total_words) * 100) : 0;
            return (
              <div
                key={lang.subject_id}
                style={{
                  background: 'var(--bg-card)',
                  borderRadius: 'var(--card-radius)',
                  border: '1px solid var(--border-color)',
                  boxShadow: 'var(--card-shadow)',
                  padding: '1.75rem',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                }}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                    <span style={{ fontSize: '2.2rem' }}>{lang.flag}</span>
                    <span style={{ fontSize: '0.75rem', fontWeight: 700, padding: '4px 10px', borderRadius: '999px', background: '#EFF6FF', color: '#1D4ED8' }}>
                      {lang.proficiency_level}
                    </span>
                  </div>

                  <h4 style={{ margin: '0 0 2px 0', fontSize: '1.3rem', color: 'var(--color-text-dark)' }}>
                    {lang.language_name}
                  </h4>
                  <p style={{ margin: '0 0 1rem 0', fontSize: '0.9rem', color: 'var(--color-text-secondary)', fontWeight: 600 }}>
                    {lang.native_name} • {lang.script} Script
                  </p>

                  {/* Word Mastery Bar */}
                  <div style={{ marginBottom: '1rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', fontWeight: 700, marginBottom: '4px', color: 'var(--color-text-secondary)' }}>
                      <span>Words Mastered</span>
                      <span>{lang.mastered_words} / {lang.total_words} ({pct}%)</span>
                    </div>
                    <div style={{ height: '7px', background: 'var(--bg-muted)', borderRadius: '999px', overflow: 'hidden' }}>
                      <div style={{ height: '100%', width: `${pct}%`, background: '#16A34A', transition: 'width 0.3s ease' }} />
                    </div>
                  </div>

                  <div style={{ fontSize: '0.82rem', color: 'var(--color-text-muted)', marginBottom: '1.25rem' }}>
                    {lang.units.length} Learning Units
                    {lang.due_words > 0 && (
                      <span style={{ marginLeft: '8px', color: '#D97706', fontWeight: 700 }}>
                        • {lang.due_words} due for review
                      </span>
                    )}
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => setSelectedLangCode(lang.language_code)}
                  style={{
                    width: '100%',
                    padding: '11px',
                    background: 'var(--color-primary)',
                    color: '#fff',
                    border: 'none',
                    borderRadius: 'var(--button-radius)',
                    fontWeight: 700,
                    cursor: 'pointer',
                  }}
                >
                  Open {lang.language_name} Studio →
                </button>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  const vocabUnits = selectedTrack.units.filter((u) => u.unit_type === 'VOCABULARY');
  const grammarUnits = selectedTrack.units.filter((u) => u.unit_type === 'GRAMMAR');
  const otherUnits = selectedTrack.units.filter((u) => u.unit_type !== 'VOCABULARY' && u.unit_type !== 'GRAMMAR');

  const renderUnitCard = (unit) => (
    <div
      key={unit.chapter_id}
      style={{
        background: 'var(--bg-card)',
        borderRadius: '20px',
        border: '1px solid var(--border-color)',
        boxShadow: '0 6px 18px rgba(0,0,0,0.04)',
        padding: '1.5rem',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
      }}
    >
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
          <span
            style={{
              fontSize: '0.72rem',
              fontWeight: 700,
              padding: '3px 9px',
              borderRadius: '999px',
              background: unit.unit_type === 'VOCABULARY' ? '#ECFDF5' : '#EEF2FF',
              color: unit.unit_type === 'VOCABULARY' ? '#047857' : '#4338CA',
            }}
          >
            {unit.unit_type === 'VOCABULARY' ? '📖 WORDS' : '📐 GRAMMAR'}
          </span>

          {unit.is_locked ? (
            <span style={{ fontSize: '0.72rem', fontWeight: 700, color: '#DC2626', background: '#FEF2F2', padding: '2px 8px', borderRadius: '10px' }}>
              🔒 Locked
            </span>
          ) : unit.is_sample ? (
            <span style={{ fontSize: '0.72rem', fontWeight: 700, color: '#059669', background: '#ECFDF5', padding: '2px 8px', borderRadius: '10px' }}>
              ✨ Free Sample
            </span>
          ) : null}
        </div>

        <h4 style={{ margin: '6px 0 8px 0', fontSize: '1.15rem', color: 'var(--color-text-dark)' }}>
          {unit.chapter_name}
        </h4>

        <p style={{ margin: '0 0 1.15rem 0', fontSize: '0.84rem', color: 'var(--color-text-secondary)' }}>
          {unit.unit_type === 'VOCABULARY'
            ? `${unit.word_count} Words (${unit.mastered_count} mastered) • ${unit.question_count} Quiz Qs`
            : `${unit.has_lesson ? 'Mini-Lesson Included • ' : ''}${unit.question_count} Practice Exercises`}
        </p>
      </div>

      {unit.is_locked ? (
        <button
          type="button"
          onClick={() => setLockedModal(unit)}
          style={{
            width: '100%',
            padding: '10px',
            background: '#F3F4F6',
            color: '#6B7280',
            border: '1px solid #D1D5DB',
            borderRadius: '12px',
            fontWeight: 700,
            cursor: 'pointer',
          }}
        >
          🔒 Ask Parent to Unlock
        </button>
      ) : (
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {unit.unit_type === 'VOCABULARY' && unit.word_count > 0 && (
            <button
              type="button"
              onClick={() => onLearnWords({ id: unit.chapter_id, name: unit.chapter_name })}
              style={{
                flex: '1 1 120px',
                padding: '10px 12px',
                background: '#059669',
                color: '#fff',
                border: 'none',
                borderRadius: '12px',
                fontWeight: 700,
                fontSize: '0.88rem',
                cursor: 'pointer',
              }}
            >
              🃏 Learn Words
            </button>
          )}
          {unit.has_lesson && (
            <button
              type="button"
              onClick={() => onOpenGrammarLesson({ id: unit.chapter_id, name: unit.chapter_name })}
              style={{
                flex: '1 1 120px',
                padding: '10px 12px',
                background: '#4F46E5',
                color: '#fff',
                border: 'none',
                borderRadius: '12px',
                fontWeight: 700,
                fontSize: '0.88rem',
                cursor: 'pointer',
              }}
            >
              📘 Read Lesson
            </button>
          )}
          {unit.question_count > 0 && (
            <button
              type="button"
              onClick={() => onStartQuiz({ id: unit.chapter_id, name: unit.chapter_name })}
              style={{
                flex: '1 1 120px',
                padding: '10px 12px',
                background: 'var(--color-primary)',
                color: '#fff',
                border: 'none',
                borderRadius: '12px',
                fontWeight: 700,
                fontSize: '0.88rem',
                cursor: 'pointer',
              }}
            >
              ✏️ Practice Quiz
            </button>
          )}
        </div>
      )}
    </div>
  );

  return (
    <div>
      {/* Selected Language Header */}
      <div
        style={{
          background: 'var(--bg-card)',
          borderRadius: 'var(--card-radius)',
          border: '1px solid var(--border-color)',
          padding: '1.5rem 1.75rem',
          marginBottom: '1.75rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <button
            type="button"
            onClick={() => setSelectedLangCode(null)}
            style={{
              padding: '8px 14px',
              background: 'var(--bg-muted)',
              border: '1px solid var(--border-color)',
              borderRadius: '10px',
              fontWeight: 700,
              cursor: 'pointer',
            }}
          >
            ← All Languages
          </button>
          <div>
            <h3 style={{ margin: 0, fontSize: '1.4rem', color: 'var(--color-text-dark)' }}>
              {selectedTrack.flag} {selectedTrack.language_name} ({selectedTrack.native_name})
            </h3>
            <p style={{ margin: '2px 0 0 0', fontSize: '0.88rem', color: 'var(--color-text-secondary)' }}>
              {selectedTrack.proficiency_level} • {selectedTrack.mastered_words} / {selectedTrack.total_words} words mastered
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => onOpenDueReview(selectedTrack.language_code)}
          style={{
            padding: '10px 18px',
            background: selectedTrack.due_words > 0 ? '#D97706' : '#0F172A',
            color: '#fff',
            border: 'none',
            borderRadius: '12px',
            fontWeight: 700,
            cursor: 'pointer',
          }}
        >
          🔁 Review Words {selectedTrack.due_words > 0 ? `(${selectedTrack.due_words} Due)` : ''}
        </button>
      </div>

      {/* Vocabulary Section */}
      {vocabUnits.length > 0 && (
        <div style={{ marginBottom: '2rem' }}>
          <h4 style={{ margin: '0 0 12px 0', fontSize: '1.15rem', color: 'var(--color-text-dark)' }}>
            📖 Vocabulary Units (Learn the Words)
          </h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: '1.25rem' }}>
            {vocabUnits.map(renderUnitCard)}
          </div>
        </div>
      )}

      {/* Grammar Section */}
      {grammarUnits.length > 0 && (
        <div style={{ marginBottom: '2rem' }}>
          <h4 style={{ margin: '0 0 12px 0', fontSize: '1.15rem', color: 'var(--color-text-dark)' }}>
            📐 Grammar Units (Learn the Grammar)
          </h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: '1.25rem' }}>
            {grammarUnits.map(renderUnitCard)}
          </div>
        </div>
      )}

      {otherUnits.length > 0 && (
        <div>
          <h4 style={{ margin: '0 0 12px 0', fontSize: '1.15rem', color: 'var(--color-text-dark)' }}>
            More Practice Units
          </h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: '1.25rem' }}>
            {otherUnits.map(renderUnitCard)}
          </div>
        </div>
      )}

      {lockedModal && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          backgroundColor: 'rgba(0, 0, 0, 0.5)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          zIndex: 9999, padding: '1rem',
        }}>
          <div style={{ background: '#fff', borderRadius: '24px', padding: '2.25rem', maxWidth: '460px', width: '100%', textAlign: 'center' }}>
            <span style={{ fontSize: '2.8rem', display: 'block', marginBottom: '0.75rem' }}>🔒</span>
            <h3 style={{ margin: '0 0 8px 0' }}>Unit Locked</h3>
            <p style={{ color: 'var(--color-primary)', fontWeight: 700, margin: '0 0 10px 0' }}>
              {lockedModal.chapter_name}
            </p>
            <p style={{ color: '#4B5563', fontSize: '0.92rem', margin: '0 0 1.5rem 0' }}>
              This language unit requires an active family plan. Ask your parent to unlock all units from the Family Hub!
            </p>
            <button
              type="button"
              onClick={() => setLockedModal(null)}
              style={{
                width: '100%', padding: '12px', background: 'var(--color-primary)',
                color: '#fff', border: 'none', borderRadius: '14px', fontWeight: 700, cursor: 'pointer',
              }}
            >
              Got It
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
