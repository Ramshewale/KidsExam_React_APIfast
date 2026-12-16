import { useState, useEffect, useCallback } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  Check,
  Languages,
  RefreshCw,
  RotateCw,
  Sparkles,
  Volume2,
} from 'lucide-react';
import axiosClient from '../api/axiosClient';
import { speakText } from '../utils/speech';

const MASTERY_BADGE = {
  NEW: { label: 'New', bg: '#F1F5F9', color: '#475569' },
  LEARNING: { label: 'Learning', bg: '#FEF3C7', color: '#B45309' },
  FAMILIAR: { label: 'Familiar', bg: '#DBEAFE', color: '#1D4ED8' },
  MASTERED: { label: 'Mastered ★', bg: '#DCFCE7', color: '#15803D' },
};

const GENDER_COLOR = (gender) => {
  if (!gender) return { bg: '#F1F5F9', color: '#334155' };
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

  const handleReview = useCallback(async (knewIt) => {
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
        setIsFlipped(false);
        setCurrentIndex((i) => i + 1);
      } else {
        setCompleted(true);
      }
    } catch (err) {
      console.error('Failed to record word review:', err);
    } finally {
      setSubmitting(false);
    }
  }, [currentIndex, currentWord, student, submitting, words.length]);

  // Keyboard shortcuts: Space/Enter flips; 1/ArrowLeft = Still Learning; 2/ArrowRight = Got It
  useEffect(() => {
    const onKeyDown = (e) => {
      if (loading || errorMsg || completed || !currentWord) return;
      if (e.code === 'Space') {
        e.preventDefault();
        setIsFlipped((f) => !f);
      } else if (isFlipped && (e.key === '1' || e.key === 'ArrowLeft')) {
        e.preventDefault();
        handleReview(false);
      } else if (isFlipped && (e.key === '2' || e.key === 'ArrowRight')) {
        e.preventDefault();
        handleReview(true);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [completed, currentWord, errorMsg, handleReview, isFlipped, loading]);

  if (loading) {
    return (
      <div style={{ maxWidth: '760px', margin: '3rem auto', textAlign: 'center', padding: '0 1.5rem' }}>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: '1.1rem', fontWeight: 700 }}>Loading vocabulary cards...</p>
      </div>
    );
  }

  if (errorMsg) {
    return (
      <div style={{ maxWidth: '640px', margin: '3rem auto', textAlign: 'center', padding: '0 1.5rem' }}>
        <div className="card-tactile" style={{ padding: '2.5rem' }}>
          <p style={{ color: 'var(--color-danger)', fontWeight: 700 }}>{errorMsg}</p>
          <button type="button" onClick={onBack} className="btn-tactile btn-primary" style={{ padding: '10px 20px', marginTop: '1rem' }}>
            <ArrowLeft size={16} /> Back to Language Studio
          </button>
        </div>
      </div>
    );
  }

  if (words.length === 0) {
    return (
      <div style={{ maxWidth: '640px', margin: '3rem auto', padding: '0 1.5rem' }}>
        <div className="card-tactile" style={{ padding: '2.5rem', textAlign: 'center' }}>
          <Sparkles size={40} color="#F59E0B" style={{ marginBottom: '0.75rem' }} />
          <h3 style={{ margin: '0 0 8px 0', fontWeight: 800 }}>
            {dueMode ? 'All Caught Up!' : 'No Words in This Unit Yet'}
          </h3>
          <p style={{ color: 'var(--color-text-secondary)', marginBottom: '1.5rem' }}>
            {dueMode
              ? 'Study a vocabulary unit first or come back later when words are due for review.'
              : 'This vocabulary unit has no active words yet.'}
          </p>
          <button type="button" onClick={onBack} className="btn-tactile btn-primary" style={{ padding: '11px 22px' }}>
            <ArrowLeft size={16} /> Back to Language Studio
          </button>
        </div>
      </div>
    );
  }

  if (completed) {
    return (
      <div style={{ maxWidth: '640px', margin: '3rem auto', padding: '0 1.5rem' }}>
        <div className="card-tactile" style={{ padding: '2.75rem 2rem', textAlign: 'center', animation: 'popIn 0.3s ease' }}>
          <div style={{ fontSize: '3.2rem', marginBottom: '0.5rem' }}>🎉</div>
          <h2 style={{ margin: '0 0 8px 0', fontWeight: 900 }}>Word Deck Complete!</h2>
          <p style={{ color: 'var(--color-text-secondary)', margin: '0 0 1.75rem 0', fontSize: '1.02rem' }}>
            You reviewed <strong>{sessionStats.reviewed}</strong> words and knew{' '}
            <strong style={{ color: 'var(--color-success)' }}>{sessionStats.known}</strong> of them!
          </p>
          <div style={{ display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap' }}>
            <button type="button" onClick={onBack} className="btn-tactile btn-secondary" style={{ padding: '12px 22px' }}>
              <ArrowLeft size={16} /> Back to Units
            </button>
            {!dueMode && meta?.question_count > 0 && onStartQuiz && (
              <button
                type="button"
                onClick={() => onStartQuiz({ id: chapter.id, name: meta.chapter_name })}
                className="btn-tactile btn-primary"
                style={{ padding: '12px 24px' }}
              >
                Take Practice Quiz <ArrowRight size={16} />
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
    <div style={{ maxWidth: '780px', margin: '1.75rem auto', padding: '0 1.25rem 3.5rem' }}>
      {/* Top Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', flexWrap: 'wrap', gap: '10px' }}>
        <button type="button" onClick={onBack} className="btn-tactile btn-secondary" style={{ padding: '8px 14px', fontSize: '0.85rem' }}>
          <ArrowLeft size={16} /> Back
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <button
            type="button"
            onClick={() => setShowTranslit((v) => !v)}
            className="btn-tactile btn-secondary"
            style={{
              padding: '7px 12px',
              borderColor: showTranslit ? '#A5B4FC' : 'var(--border-color)',
              background: showTranslit ? '#EEF2FF' : '#fff',
              color: showTranslit ? 'var(--color-primary)' : 'var(--color-text-secondary)',
              fontSize: '0.82rem',
            }}
          >
            <Languages size={15} /> {showTranslit ? 'Transliteration: ON' : 'Transliteration: OFF'}
          </button>

          {!dueMode && meta?.question_count > 0 && onStartQuiz && (
            <button
              type="button"
              onClick={() => onStartQuiz({ id: chapter.id, name: meta.chapter_name })}
              className="btn-tactile btn-success"
              style={{ padding: '7px 14px', fontSize: '0.82rem' }}
            >
              Skip to Quiz <ArrowRight size={15} />
            </button>
          )}
        </div>
      </div>

      {/* Progress */}
      <div style={{ marginBottom: '1.5rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.85rem', fontWeight: 800 }}>
          <span style={{ color: 'var(--color-text-secondary)' }}>
            {meta?.flag || '🌍'} {meta?.chapter_name}
          </span>
          <span style={{ color: 'var(--color-primary)' }}>
            Word {currentIndex + 1} of {words.length}
          </span>
        </div>
        <div style={{ height: '12px', background: 'var(--bg-muted)', borderRadius: '999px', overflow: 'hidden', border: '1px solid var(--border-color)' }}>
          <div style={{ height: '100%', width: `${progressPct}%`, background: 'var(--color-success)', borderRadius: '999px', transition: 'width 0.3s ease' }} />
        </div>
      </div>

      {/* 3D Flip Flashcard */}
      <div
        className="flip-scene"
        style={{ marginBottom: '1.5rem', cursor: 'pointer' }}
        onClick={() => setIsFlipped((f) => !f)}
      >
        <div className={`flip-inner ${isFlipped ? 'is-flipped' : ''}`}>
          {/* FRONT FACE */}
          <div
            className="flip-face card-tactile"
            style={{
              padding: '2rem 1.75rem',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              textAlign: 'center',
              gap: '12px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
              <span style={{ padding: '4px 12px', borderRadius: '999px', fontSize: '0.76rem', fontWeight: 800, background: badge.bg, color: badge.color }}>
                {badge.label}
              </span>
              {currentWord.part_of_speech && (
                <span style={{ padding: '4px 12px', borderRadius: '999px', fontSize: '0.76rem', fontWeight: 800, background: 'var(--bg-muted)', color: 'var(--color-text-secondary)' }}>
                  {currentWord.part_of_speech}
                </span>
              )}
              {currentWord.gender_or_article && (
                <span style={{ padding: '4px 12px', borderRadius: '999px', fontSize: '0.76rem', fontWeight: 800, background: gBadge.bg, color: gBadge.color }}>
                  {currentWord.gender_or_article}
                </span>
              )}
            </div>

            <h2 style={{ margin: '6px 0 2px 0', fontSize: '2.5rem', fontWeight: 900, color: 'var(--color-text-dark)' }}>
              {currentWord.word}
            </h2>

            {showTranslit && currentWord.transliteration && (
              <p style={{ margin: 0, fontSize: '1.1rem', color: 'var(--color-primary)', fontWeight: 700 }}>
                /{currentWord.transliteration}/
              </p>
            )}

            <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', justifyContent: 'center', marginTop: '8px' }}>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  speakText(currentWord.word, currentWord.audio_lang || 'en-US');
                }}
                className="btn-tactile"
                style={{
                  padding: '8px 18px', borderRadius: '999px',
                  borderColor: '#BFDBFE', background: '#EFF6FF', color: '#1D4ED8', fontSize: '0.88rem',
                }}
              >
                <Volume2 size={16} /> Listen
              </button>
              <span style={{
                display: 'inline-flex', alignItems: 'center', gap: '6px',
                padding: '8px 16px', borderRadius: '999px',
                background: '#F1F5F9', color: '#475569', fontWeight: 800, fontSize: '0.84rem',
              }}>
                <RotateCw size={14} /> Tap or Press Space to Flip
              </span>
            </div>
          </div>

          {/* BACK FACE */}
          <div
            className="flip-face flip-back card-tactile"
            style={{
              padding: '1.75rem',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'space-between',
              gap: '12px',
            }}
          >
            <div style={{ background: '#ECFDF5', border: '2px solid #A7F3D0', borderRadius: '16px', padding: '1rem 1.25rem', textAlign: 'center' }}>
              <span style={{ fontSize: '0.75rem', fontWeight: 800, color: '#047857', textTransform: 'uppercase' }}>
                English Meaning
              </span>
              <div style={{ fontSize: '1.5rem', fontWeight: 900, color: '#065F46', marginTop: '4px' }}>
                {currentWord.meaning_en}
              </div>
              {currentWord.plural_form && (
                <div style={{ marginTop: '4px', fontSize: '0.86rem', color: '#047857', fontWeight: 700 }}>
                  Plural: <strong>{currentWord.plural_form}</strong>
                </div>
              )}
            </div>

            {currentWord.example_sentence && (
              <div style={{ background: '#FFFBEB', border: '2px solid #FDE68A', borderRadius: '16px', padding: '1rem 1.25rem', textAlign: 'left' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontSize: '0.74rem', fontWeight: 800, color: '#B45309', textTransform: 'uppercase' }}>
                    Example Sentence
                  </span>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      speakText(currentWord.example_sentence, currentWord.audio_lang || 'en-US');
                    }}
                    className="btn-tactile"
                    style={{
                      background: '#FEF3C7', borderColor: '#FCD34D', color: '#92400E',
                      padding: '4px 10px', borderRadius: '10px', fontSize: '0.78rem',
                    }}
                  >
                    <Volume2 size={14} /> Hear
                  </button>
                </div>
                <p style={{ margin: '0 0 3px 0', fontSize: '1.02rem', fontWeight: 800, color: '#78350F' }}>
                  {currentWord.example_sentence}
                </p>
                {showTranslit && currentWord.example_transliteration && (
                  <p style={{ margin: '0 0 3px 0', fontSize: '0.86rem', color: '#B45309', fontStyle: 'italic' }}>
                    {currentWord.example_transliteration}
                  </p>
                )}
                {currentWord.example_translation && (
                  <p style={{ margin: 0, fontSize: '0.9rem', color: '#475569' }}>
                    “{currentWord.example_translation}”
                  </p>
                )}
              </div>
            )}

            <div style={{ textAlign: 'center', fontSize: '0.78rem', fontWeight: 700, color: 'var(--color-text-muted)' }}>
              Tap card to flip back • Rate yourself below
            </div>
          </div>
        </div>
      </div>

      {/* SRS Rating Controls */}
      {isFlipped ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: '12px', animation: 'fadeIn 0.2s ease' }}>
          <button
            type="button"
            disabled={submitting}
            onClick={() => handleReview(false)}
            className="btn-tactile btn-danger"
            style={{ padding: '14px 18px', fontSize: '0.95rem' }}
          >
            <RefreshCw size={16} /> Still Learning [1]
          </button>
          <button
            type="button"
            disabled={submitting}
            onClick={() => handleReview(true)}
            className="btn-tactile btn-success"
            style={{ padding: '14px 18px', fontSize: '0.95rem' }}
          >
            <Check size={17} /> Got It! Next [2] <ArrowRight size={16} />
          </button>
        </div>
      ) : (
        <div style={{ textAlign: 'center' }}>
          <button
            type="button"
            onClick={() => setIsFlipped(true)}
            className="btn-tactile btn-primary"
            style={{ padding: '14px 36px', fontSize: '1rem' }}
          >
            Flip Card to Reveal Meaning
          </button>
        </div>
      )}
    </div>
  );
}
