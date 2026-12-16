import { useState, useEffect } from 'react';
import axiosClient from '../api/axiosClient';
import { speakText } from '../utils/speech';

const MASTERY_BADGE = {
  NEW: { label: 'New', bg: '#F3F4F6', color: '#4B5563' },
  LEARNING: { label: 'Learning', bg: '#FEF3C7', color: '#B45309' },
  FAMILIAR: { label: 'Familiar', bg: '#DBEAFE', color: '#1D4ED8' },
  MASTERED: { label: 'Mastered ★', bg: '#DCFCE7', color: '#15803D' },
};

const GENDER_COLOR = (gender) => {
  if (!gender) return { bg: '#F3F4F6', color: '#374151' };
  const g = gender.toLowerCase();
  if (g === 'der' || g.includes('पुल्लिंग') || g.includes('(m)')) return { bg: '#DBEAFE', color: '#1E40AF' };
  if (g === 'die' || g.includes('स्त्रीलिंग') || g.includes('(f)')) return { bg: '#FCE7F3', color: '#9D174D' };
  if (g === 'das' || g.includes('नपुंसक') || g.includes('(n)')) return { bg: '#DCFCE7', color: '#166534' };
  return { bg: '#EDE9FE', color: '#5B21B6' };
};

export default function LanguageLearnView({
  student,
  chapter,
  dueMode = false,
  languageCode = null,
  onBack,
  onStartQuiz,
}) {
  const [meta, setMeta] = useState(null);
  const [words, setWords] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  const [showTranslit, setShowTranslit] = useState(true);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [sessionStats, setSessionStats] = useState({ reviewed: 0, known: 0 });
  const [completed, setCompleted] = useState(false);

  useEffect(() => {
    let active = true;
    const loadWords = async () => {
      try {
        if (dueMode) {
          const params = new URLSearchParams({ student_id: String(student?.id || 1), limit: '20' });
          if (languageCode) params.append('language_code', languageCode);
          const res = await axiosClient.get(`/languages/reviews/due?${params.toString()}`);
          if (!active) return;
          setWords(Array.isArray(res.data) ? res.data : []);
          setMeta({
            chapter_name: 'Daily Spaced-Repetition Word Review',
            language_name: languageCode ? languageCode.toUpperCase() : 'Language Studio',
            flag: '🔁',
            question_count: 0,
          });
        } else if (chapter?.id) {
          const q = student?.id ? `?student_id=${student.id}` : '';
          const res = await axiosClient.get(`/languages/chapters/${chapter.id}/learn${q}`);
          if (!active) return;
          setMeta(res.data);
          setWords(Array.isArray(res.data?.words) ? res.data.words : []);
        }
        if (active) {
          setErrorMsg('');
          setCurrentIndex(0);
          setIsFlipped(false);
          setCompleted(false);
          setSessionStats({ reviewed: 0, known: 0 });
        }
      } catch (err) {
        if (active) {
          setErrorMsg(err.response?.data?.detail || 'Failed to load vocabulary deck.');
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    loadWords();
    return () => {
      active = false;
    };
  }, [chapter?.id, dueMode, languageCode, student?.id]);

  const currentWord = words[currentIndex];

  const handleReview = async (knewIt) => {
    if (!currentWord || submitting) return;
    setSubmitting(true);
    try {
      if (student?.id) {
        const res = await axiosClient.post(`/languages/words/${currentWord.id}/review`, {
          student_id: student.id,
          knew_it: knewIt,
        });
        setWords((prev) =>
          prev.map((w, idx) =>
            idx === currentIndex
              ? { ...w, mastery_level: res.data.mastery_level, box: res.data.box }
              : w
          )
        );
      }
      setSessionStats((prev) => ({
        reviewed: prev.reviewed + 1,
        known: prev.known + (knewIt ? 1 : 0),
      }));

      if (currentIndex + 1 < words.length) {
        setCurrentIndex((i) => i + 1);
        setIsFlipped(false);
      } else {
        setCompleted(true);
      }
    } catch (err) {
      console.error('Failed to record word review:', err);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div style={{ maxWidth: '760px', margin: '3rem auto', textAlign: 'center', padding: '0 1.5rem' }}>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: '1.1rem' }}>Loading vocabulary cards...</p>
      </div>
    );
  }

  if (errorMsg) {
    return (
      <div style={{ maxWidth: '760px', margin: '3rem auto', textAlign: 'center', padding: '0 1.5rem' }}>
        <p style={{ color: '#DC2626', fontWeight: 700 }}>{errorMsg}</p>
        <button
          type="button"
          onClick={onBack}
          style={{
            marginTop: '1rem',
            padding: '10px 20px',
            background: 'var(--color-primary)',
            color: '#fff',
            border: 'none',
            borderRadius: '12px',
            fontWeight: 700,
            cursor: 'pointer',
          }}
        >
          ← Back to Language Studio
        </button>
      </div>
    );
  }

  if (words.length === 0) {
    return (
      <div style={{ maxWidth: '680px', margin: '3rem auto', padding: '0 1.5rem' }}>
        <div
          style={{
            background: 'var(--bg-card)',
            borderRadius: 'var(--card-radius)',
            border: '1px solid var(--border-color)',
            padding: '2.5rem',
            textAlign: 'center',
            boxShadow: 'var(--card-shadow)',
          }}
        >
          <span style={{ fontSize: '2.5rem', display: 'block', marginBottom: '0.75rem' }}>🌟</span>
          <h3 style={{ margin: '0 0 8px 0' }}>
            {dueMode ? 'All Caught Up!' : 'No Words in This Unit Yet'}
          </h3>
          <p style={{ color: 'var(--color-text-secondary)', marginBottom: '1.5rem' }}>
            {dueMode
              ? 'Study a vocabulary unit first or come back later when words are due for review.'
              : 'This vocabulary unit has no active words yet.'}
          </p>
          <button
            type="button"
            onClick={onBack}
            style={{
              padding: '10px 22px',
              background: 'var(--color-primary)',
              color: '#fff',
              border: 'none',
              borderRadius: 'var(--button-radius)',
              fontWeight: 700,
              cursor: 'pointer',
            }}
          >
            ← Back to Language Studio
          </button>
        </div>
      </div>
    );
  }

  if (completed) {
    return (
      <div style={{ maxWidth: '680px', margin: '3rem auto', padding: '0 1.5rem' }}>
        <div
          style={{
            background: 'var(--bg-card)',
            borderRadius: 'var(--card-radius)',
            border: '1px solid var(--border-color)',
            padding: '2.5rem',
            textAlign: 'center',
            boxShadow: 'var(--card-shadow)',
          }}
        >
          <span style={{ fontSize: '3rem', display: 'block', marginBottom: '0.5rem' }}>🎉</span>
          <h2 style={{ margin: '0 0 8px 0' }}>Word Deck Complete!</h2>
          <p style={{ color: 'var(--color-text-secondary)', margin: '0 0 1.5rem 0' }}>
            You reviewed <strong>{sessionStats.reviewed}</strong> words and knew{' '}
            <strong style={{ color: '#16a34a' }}>{sessionStats.known}</strong> of them!
          </p>
          <div style={{ display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap' }}>
            <button
              type="button"
              onClick={onBack}
              style={{
                padding: '12px 22px',
                background: 'var(--bg-muted)',
                color: 'var(--color-text-dark)',
                border: '1px solid var(--border-color)',
                borderRadius: 'var(--button-radius)',
                fontWeight: 700,
                cursor: 'pointer',
              }}
            >
              ← Back to Units
            </button>
            {!dueMode && meta?.question_count > 0 && onStartQuiz && (
              <button
                type="button"
                onClick={() => onStartQuiz({ id: chapter.id, name: meta.chapter_name })}
                style={{
                  padding: '12px 24px',
                  background: 'var(--color-primary)',
                  color: '#fff',
                  border: 'none',
                  borderRadius: 'var(--button-radius)',
                  fontWeight: 700,
                  cursor: 'pointer',
                }}
              >
                Take Practice Quiz →
              </button>
            )}
          </div>
        </div>
      </div>
    );
  }

  const badge = MASTERY_BADGE[currentWord.mastery_level] || MASTERY_BADGE.NEW;
  const gBadge = GENDER_COLOR(currentWord.gender_or_article);
  const progressPct = Math.round(((currentIndex + 1) / words.length) * 100);

  return (
    <div style={{ maxWidth: '820px', margin: '2rem auto', padding: '0 1.5rem 3rem' }}>
      {/* Top Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', flexWrap: 'wrap', gap: '10px' }}>
        <button
          type="button"
          onClick={onBack}
          style={{
            padding: '8px 14px',
            background: 'var(--bg-card)',
            border: '1px solid var(--border-color)',
            borderRadius: '10px',
            fontWeight: 600,
            cursor: 'pointer',
          }}
        >
          ← Back
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button
            type="button"
            onClick={() => setShowTranslit((v) => !v)}
            style={{
              padding: '7px 12px',
              borderRadius: '10px',
              border: '1px solid var(--border-color)',
              background: showTranslit ? '#EFF6FF' : 'var(--bg-card)',
              color: showTranslit ? '#1D4ED8' : 'var(--color-text-secondary)',
              fontWeight: 600,
              fontSize: '0.82rem',
              cursor: 'pointer',
            }}
          >
            {showTranslit ? '🔤 Transliteration: ON' : '🔤 Transliteration: OFF'}
          </button>

          {!dueMode && meta?.question_count > 0 && onStartQuiz && (
            <button
              type="button"
              onClick={() => onStartQuiz({ id: chapter.id, name: meta.chapter_name })}
              style={{
                padding: '7px 14px',
                borderRadius: '10px',
                border: 'none',
                background: '#16A34A',
                color: '#fff',
                fontWeight: 700,
                fontSize: '0.82rem',
                cursor: 'pointer',
              }}
            >
              Skip to Quiz →
            </button>
          )}
        </div>
      </div>

      {/* Progress */}
      <div style={{ marginBottom: '1.5rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.85rem', fontWeight: 700 }}>
          <span style={{ color: 'var(--color-text-secondary)' }}>
            {meta?.flag || '🌍'} {meta?.chapter_name}
          </span>
          <span style={{ color: 'var(--color-primary)' }}>
            Word {currentIndex + 1} of {words.length}
          </span>
        </div>
        <div style={{ height: '8px', background: 'var(--bg-muted)', borderRadius: '999px', overflow: 'hidden' }}>
          <div style={{ height: '100%', width: `${progressPct}%`, background: 'var(--color-primary)', transition: 'width 0.3s ease' }} />
        </div>
      </div>

      {/* Flashcard */}
      <div
        style={{
          background: 'var(--bg-card)',
          borderRadius: 'var(--card-radius)',
          border: '1px solid var(--border-color)',
          boxShadow: 'var(--card-shadow)',
          padding: '2.25rem 2rem',
          textAlign: 'center',
          animation: 'fadeIn 0.2s ease',
        }}
      >
        {/* Metadata Badges */}
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '1.25rem' }}>
          <span style={{ padding: '4px 12px', borderRadius: '999px', fontSize: '0.75rem', fontWeight: 700, background: badge.bg, color: badge.color }}>
            {badge.label}
          </span>
          {currentWord.part_of_speech && (
            <span style={{ padding: '4px 12px', borderRadius: '999px', fontSize: '0.75rem', fontWeight: 700, background: 'var(--bg-muted)', color: 'var(--color-text-secondary)' }}>
              {currentWord.part_of_speech}
            </span>
          )}
          {currentWord.gender_or_article && (
            <span style={{ padding: '4px 12px', borderRadius: '999px', fontSize: '0.75rem', fontWeight: 700, background: gBadge.bg, color: gBadge.color }}>
              {currentWord.gender_or_article}
            </span>
          )}
        </div>

        {/* Target Word + Audio */}
        <div style={{ marginBottom: '0.75rem' }}>
          <h2 style={{ margin: '0 0 8px 0', fontSize: '2.4rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>
            {currentWord.word}
          </h2>
          {showTranslit && currentWord.transliteration && (
            <p style={{ margin: '0 0 12px 0', fontSize: '1.1rem', color: 'var(--color-primary)', fontWeight: 600 }}>
              /{currentWord.transliteration}/
            </p>
          )}
          <button
            type="button"
            onClick={() => speakText(currentWord.word, currentWord.audio_lang || 'en-US')}
            style={{
              padding: '8px 18px',
              borderRadius: '999px',
              border: '1.5px solid #BFDBFE',
              background: '#EFF6FF',
              color: '#1D4ED8',
              fontWeight: 700,
              fontSize: '0.9rem',
              cursor: 'pointer',
            }}
          >
            🔊 Listen Pronunciation
          </button>
        </div>

        {/* Meaning & Example Area */}
        {!isFlipped ? (
          <div style={{ marginTop: '2rem' }}>
            <button
              type="button"
              onClick={() => setIsFlipped(true)}
              style={{
                padding: '14px 36px',
                borderRadius: 'var(--button-radius)',
                border: 'none',
                background: 'var(--color-primary)',
                color: '#fff',
                fontWeight: 700,
                fontSize: '1rem',
                cursor: 'pointer',
              }}
            >
              Show Meaning & Example
            </button>
          </div>
        ) : (
          <div style={{ marginTop: '1.75rem', animation: 'fadeIn 0.2s ease' }}>
            <div
              style={{
                background: '#F0FDF4',
                border: '1.5px solid #BBF7D0',
                borderRadius: '16px',
                padding: '1.25rem',
                marginBottom: '1.25rem',
              }}
            >
              <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#15803D', textTransform: 'uppercase' }}>
                English Meaning
              </span>
              <div style={{ fontSize: '1.45rem', fontWeight: 800, color: '#166534', marginTop: '4px' }}>
                {currentWord.meaning_en}
              </div>
              {currentWord.plural_form && (
                <div style={{ marginTop: '6px', fontSize: '0.88rem', color: '#15803D' }}>
                  Plural: <strong>{currentWord.plural_form}</strong>
                </div>
              )}
            </div>

            {currentWord.example_sentence && (
              <div
                style={{
                  background: '#FFFBEB',
                  border: '1.5px solid #FDE68A',
                  borderRadius: '16px',
                  padding: '1.25rem',
                  textAlign: 'left',
                  marginBottom: '1.5rem',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#B45309', textTransform: 'uppercase' }}>
                    Example Sentence
                  </span>
                  <button
                    type="button"
                    onClick={() => speakText(currentWord.example_sentence, currentWord.audio_lang || 'en-US')}
                    style={{
                      background: '#FEF3C7',
                      border: '1px solid #FCD34D',
                      borderRadius: '8px',
                      padding: '4px 10px',
                      fontSize: '0.78rem',
                      fontWeight: 700,
                      color: '#92400E',
                      cursor: 'pointer',
                    }}
                  >
                    🔊 Hear Sentence
                  </button>
                </div>
                <p style={{ margin: '0 0 4px 0', fontSize: '1.05rem', fontWeight: 700, color: '#78350F' }}>
                  {currentWord.example_sentence}
                </p>
                {showTranslit && currentWord.example_transliteration && (
                  <p style={{ margin: '0 0 4px 0', fontSize: '0.9rem', color: '#B45309', fontStyle: 'italic' }}>
                    {currentWord.example_transliteration}
                  </p>
                )}
                {currentWord.example_translation && (
                  <p style={{ margin: 0, fontSize: '0.92rem', color: '#4B5563' }}>
                    “{currentWord.example_translation}”
                  </p>
                )}
              </div>
            )}

            {/* Self-Assessment SRS Buttons */}
            <div style={{ display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap' }}>
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleReview(false)}
                style={{
                  flex: '1 1 180px',
                  padding: '13px 20px',
                  borderRadius: 'var(--button-radius)',
                  border: '1.5px solid #FECACA',
                  background: '#FEF2F2',
                  color: '#B91C1C',
                  fontWeight: 700,
                  fontSize: '0.95rem',
                  cursor: 'pointer',
                }}
              >
                🔁 Still Learning (Review Soon)
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleReview(true)}
                style={{
                  flex: '1 1 180px',
                  padding: '13px 20px',
                  borderRadius: 'var(--button-radius)',
                  border: 'none',
                  background: '#16A34A',
                  color: '#fff',
                  fontWeight: 700,
                  fontSize: '0.95rem',
                  cursor: 'pointer',
                }}
              >
                ✓ Got It! Next Word →
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
