import { useState, useEffect } from 'react';
import { ArrowLeft, ArrowRight, BookOpen, Layers, Lock, PenLine, RefreshCw, Sparkles } from 'lucide-react';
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
      <div className="card-tactile" style={{ padding: '3rem', textAlign: 'center' }}>
        <p style={{ color: 'var(--color-text-secondary)', margin: 0, fontWeight: 700 }}>Loading Language Studio...</p>
      </div>
    );
  }

  if (catalog.length === 0) {
    return (
      <div className="card-tactile" style={{ padding: '3rem', textAlign: 'center' }}>
        <p style={{ color: 'var(--color-text-secondary)', margin: 0, fontWeight: 700 }}>
          No languages published yet. Ask your Admin to seed or publish language tracks!
        </p>
      </div>
    );
  }

  const selectedTrack = catalog.find((l) => l.language_code === selectedLangCode);

  if (!selectedTrack) {
    return (
      <div>
        <div style={{ marginBottom: '1.25rem' }}>
          <h3 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>
            Choose a Language to Learn
          </h3>
          <p style={{ margin: '4px 0 0 0', fontSize: '0.92rem', color: 'var(--color-text-secondary)', fontWeight: 600 }}>
            Build vocabulary with 3D flashcards + spaced repetition and master grammar rules step by step.
          </p>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: '1.25rem' }}>
          {catalog.map((lang) => {
            const pct = lang.total_words > 0 ? Math.round((lang.mastered_words / lang.total_words) * 100) : 0;
            return (
              <div
                key={lang.subject_id}
                className="card-tactile"
                style={{
                  padding: '1.5rem',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                }}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                    <span style={{ fontSize: '2.2rem' }}>{lang.flag}</span>
                    <span style={{ fontSize: '0.74rem', fontWeight: 800, padding: '4px 10px', borderRadius: '999px', background: '#EEF2FF', color: 'var(--color-primary)' }}>
                      {lang.proficiency_level}
                    </span>
                  </div>

                  <h4 style={{ margin: '0 0 2px 0', fontSize: '1.3rem', fontWeight: 900, color: 'var(--color-text-dark)' }}>
                    {lang.language_name}
                  </h4>
                  <p style={{ margin: '0 0 1rem 0', fontSize: '0.88rem', color: 'var(--color-text-secondary)', fontWeight: 700 }}>
                    {lang.native_name} • {lang.script} Script
                  </p>

                  {/* Word Mastery Bar */}
                  <div style={{ marginBottom: '1rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', fontWeight: 800, marginBottom: '5px', color: 'var(--color-text-secondary)' }}>
                      <span>Words Mastered</span>
                      <span>{lang.mastered_words} / {lang.total_words} ({pct}%)</span>
                    </div>
                    <div style={{ height: '10px', background: 'var(--bg-muted)', borderRadius: '999px', overflow: 'hidden', border: '1px solid var(--border-color)' }}>
                      <div style={{ height: '100%', width: `${pct}%`, background: 'var(--color-success)', borderRadius: '999px', transition: 'width 0.3s ease' }} />
                    </div>
                  </div>

                  <div style={{ fontSize: '0.82rem', color: 'var(--color-text-secondary)', fontWeight: 600, marginBottom: '1.25rem' }}>
                    {lang.units.length} Learning Units
                    {lang.due_words > 0 && (
                      <span style={{ marginLeft: '8px', color: '#D97706', fontWeight: 800 }}>
                        • {lang.due_words} due for review
                      </span>
                    )}
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => setSelectedLangCode(lang.language_code)}
                  className="btn-tactile btn-primary"
                  style={{ width: '100%', padding: '11px', fontSize: '0.94rem' }}
                >
                  Open {lang.language_name} <ArrowRight size={16} />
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
      className="card-tactile"
      style={{
        padding: '1.5rem',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
      }}
    >
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <span
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '5px',
              fontSize: '0.72rem',
              fontWeight: 800,
              padding: '3px 10px',
              borderRadius: '999px',
              background: unit.unit_type === 'VOCABULARY' ? '#ECFDF5' : '#EEF2FF',
              color: unit.unit_type === 'VOCABULARY' ? '#047857' : '#4338CA',
            }}
          >
            {unit.unit_type === 'VOCABULARY' ? <><Layers size={12} /> WORDS</> : <><BookOpen size={12} /> GRAMMAR</>}
          </span>

          {unit.is_locked ? (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '0.72rem', fontWeight: 800, color: '#DC2626', background: '#FEF2F2', padding: '3px 9px', borderRadius: '999px' }}>
              <Lock size={12} /> Locked
            </span>
          ) : unit.is_sample ? (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '0.72rem', fontWeight: 800, color: '#059669', background: '#ECFDF5', padding: '3px 9px', borderRadius: '999px' }}>
              <Sparkles size={12} /> Free Sample
            </span>
          ) : null}
        </div>

        <h4 style={{ margin: '6px 0 8px 0', fontSize: '1.15rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>
          {unit.chapter_name}
        </h4>

        <p style={{ margin: '0 0 1.25rem 0', fontSize: '0.85rem', fontWeight: 600, color: 'var(--color-text-secondary)' }}>
          {unit.unit_type === 'VOCABULARY'
            ? `${unit.word_count} Words (${unit.mastered_count} mastered) • ${unit.question_count} Quiz Qs`
            : `${unit.has_lesson ? 'Mini-Lesson Included • ' : ''}${unit.question_count} Practice Exercises`}
        </p>
      </div>

      {unit.is_locked ? (
        <button
          type="button"
          onClick={() => setLockedModal(unit)}
          className="btn-tactile btn-secondary"
          style={{ width: '100%', padding: '10px', background: '#F8FAFC', color: '#64748B', fontSize: '0.9rem' }}
        >
          <Lock size={15} /> Ask Parent to Unlock
        </button>
      ) : (
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {unit.unit_type === 'VOCABULARY' && unit.word_count > 0 && (
            <button
              type="button"
              onClick={() => onLearnWords({ id: unit.chapter_id, name: unit.chapter_name })}
              className="btn-tactile btn-success"
              style={{ flex: '1 1 120px', padding: '10px 12px', fontSize: '0.86rem' }}
            >
              <Layers size={15} /> Learn Words
            </button>
          )}
          {unit.has_lesson && (
            <button
              type="button"
              onClick={() => onOpenGrammarLesson({ id: unit.chapter_id, name: unit.chapter_name })}
              className="btn-tactile"
              style={{ flex: '1 1 120px', padding: '10px 12px', fontSize: '0.86rem', background: '#6366F1', borderColor: '#4338CA', color: '#fff' }}
            >
              <BookOpen size={15} /> Read Lesson
            </button>
          )}
          {unit.question_count > 0 && (
            <button
              type="button"
              onClick={() => onStartQuiz({ id: unit.chapter_id, name: unit.chapter_name })}
              className="btn-tactile btn-primary"
              style={{ flex: '1 1 120px', padding: '10px 12px', fontSize: '0.86rem' }}
            >
              <PenLine size={15} /> Practice Quiz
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
        className="card-tactile"
        style={{
          padding: '1.35rem 1.5rem',
          marginBottom: '1.75rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>
          <button
            type="button"
            onClick={() => setSelectedLangCode(null)}
            className="btn-tactile btn-secondary"
            style={{ padding: '8px 14px', fontSize: '0.85rem' }}
          >
            <ArrowLeft size={15} /> All Languages
          </button>
          <div>
            <h3 style={{ margin: 0, fontSize: '1.4rem', fontWeight: 900, color: 'var(--color-text-dark)' }}>
              {selectedTrack.flag} {selectedTrack.language_name} ({selectedTrack.native_name})
            </h3>
            <p style={{ margin: '2px 0 0 0', fontSize: '0.88rem', fontWeight: 600, color: 'var(--color-text-secondary)' }}>
              {selectedTrack.proficiency_level} • {selectedTrack.mastered_words} / {selectedTrack.total_words} words mastered
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => onOpenDueReview(selectedTrack.language_code)}
          className={`btn-tactile ${selectedTrack.due_words > 0 ? 'btn-warning' : 'btn-primary'}`}
          style={{ padding: '10px 18px', fontSize: '0.9rem' }}
        >
          <RefreshCw size={16} /> Review Words {selectedTrack.due_words > 0 ? `(${selectedTrack.due_words} Due)` : ''}
        </button>
      </div>

      {vocabUnits.length > 0 && (
        <div style={{ marginBottom: '2rem' }}>
          <h4 style={{ margin: '0 0 12px 0', fontSize: '1.15rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>
            📖 Vocabulary Units (Learn the Words)
          </h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: '1.25rem' }}>
            {vocabUnits.map(renderUnitCard)}
          </div>
        </div>
      )}

      {grammarUnits.length > 0 && (
        <div style={{ marginBottom: '2rem' }}>
          <h4 style={{ margin: '0 0 12px 0', fontSize: '1.15rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>
            📐 Grammar Units (Learn the Grammar)
          </h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: '1.25rem' }}>
            {grammarUnits.map(renderUnitCard)}
          </div>
        </div>
      )}

      {otherUnits.length > 0 && (
        <div>
          <h4 style={{ margin: '0 0 12px 0', fontSize: '1.15rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>
            More Practice Units
          </h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: '1.25rem' }}>
            {otherUnits.map(renderUnitCard)}
          </div>
        </div>
      )}

      {lockedModal && (
        <div style={{
          position: 'fixed', inset: 0, backgroundColor: 'rgba(15, 23, 42, 0.55)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '1rem',
        }}>
          <div className="card-tactile" style={{ padding: '2.25rem', maxWidth: '460px', width: '100%', textAlign: 'center', animation: 'popIn 0.2s ease' }}>
            <div style={{ width: '60px', height: '60px', borderRadius: '18px', background: '#FEF2F2', border: '2px solid #FECACA', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1rem' }}>
              <Lock size={28} color="#DC2626" />
            </div>
            <h3 style={{ margin: '0 0 8px 0', fontWeight: 900 }}>Unit Locked</h3>
            <p style={{ color: 'var(--color-primary)', fontWeight: 800, margin: '0 0 10px 0' }}>
              {lockedModal.chapter_name}
            </p>
            <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.92rem', margin: '0 0 1.5rem 0' }}>
              This language unit requires an active family plan. Ask your parent to unlock all units from the Family Hub!
            </p>
            <button
              type="button"
              onClick={() => setLockedModal(null)}
              className="btn-tactile btn-primary"
              style={{ width: '100%', padding: '12px' }}
            >
              Got It
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
