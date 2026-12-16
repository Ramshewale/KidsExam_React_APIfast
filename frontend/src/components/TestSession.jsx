import { useState, useEffect, useRef, useCallback } from 'react';
import {
  ArrowRight,
  CheckCircle2,
  Clock,
  Lightbulb,
  SkipForward,
  Sparkles,
  Target,
  Volume2,
  X,
  XCircle,
} from 'lucide-react';
import axiosClient from '../api/axiosClient';
import { speakText } from '../utils/speech';

function evaluateLocalAnswer(q, selectedOptionIndex, customAnswerText) {
  const qType = (q?.question_type || 'MCQ').toUpperCase();
  const meta = q?.metadata_json || {};
  if (qType === 'TYPED_WORD') {
    if (!customAnswerText) return false;
    const norm = customAnswerText.trim().toLowerCase().replace(/\s+/g, ' ');
    const accepted = meta.accepted_answers || (q.correct_answer ? [q.correct_answer] : []);
    return accepted.some((a) => String(a).trim().toLowerCase().replace(/\s+/g, ' ') === norm);
  }
  if (qType === 'SENTENCE_ORDER' || qType === 'MATCH_PAIRS') {
    if (!customAnswerText || !q.correct_answer) return false;
    return customAnswerText.trim().replace(/\s+/g, ' ') === q.correct_answer.trim().replace(/\s+/g, ' ');
  }
  let targetIdx = q.correct_option_index;
  if (targetIdx === undefined || targetIdx === null) {
    targetIdx = (q.options || []).findIndex((opt) => opt.trim() === (q.correct_answer || '').trim());
  }
  return selectedOptionIndex !== null && selectedOptionIndex === targetIdx;
}

function formatTimer(secs) {
  const m = String(Math.floor(secs / 60)).padStart(2, '0');
  const s = String(secs % 60).padStart(2, '0');
  return `${m}:${s}`;
}

export default function TestSession({
  student,
  chapter,
  customQuestions = null,
  isMistakesMode = false,
  onCompleteTest,
  onExit,
}) {
  const [questions, setQuestions] = useState(() =>
    Array.isArray(customQuestions) ? customQuestions : []
  );
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedOptionIndex, setSelectedOptionIndex] = useState(null);
  const [typedAnswer, setTypedAnswer] = useState('');
  const [orderedTileIndices, setOrderedTileIndices] = useState([]);
  const [selectedLeftPair, setSelectedLeftPair] = useState(null);
  const [matchedPairs, setMatchedPairs] = useState({});
  const [hasAnswered, setHasAnswered] = useState(false);
  const [isSkipped, setIsSkipped] = useState(false);
  const [answers, setAnswers] = useState([]);
  const [loading, setLoading] = useState(() => !Array.isArray(customQuestions));
  const [errorMsg, setErrorMsg] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showExitModal, setShowExitModal] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const sessionStartRef = useRef(0);
  const questionStartRef = useRef(0);

  useEffect(() => {
    questionStartRef.current = Date.now();
  }, [currentIndex]);

  useEffect(() => {
    if (loading || questions.length === 0) return undefined;
    if (!sessionStartRef.current) {
      sessionStartRef.current = Date.now();
    }
    const timer = setInterval(() => {
      setElapsedSeconds(Math.floor((Date.now() - sessionStartRef.current) / 1000));
    }, 1000);
    return () => clearInterval(timer);
  }, [loading, questions.length]);

  useEffect(() => {
    if (Array.isArray(customQuestions)) {
      sessionStartRef.current = Date.now();
      questionStartRef.current = Date.now();
      return undefined;
    }
    if (!chapter?.id) return undefined;
    let active = true;
    const loadQuestions = async () => {
      const sidParam = student?.id ? `?student_id=${student.id}` : '';
      try {
        const res = await axiosClient.get(`/exams/chapters/${chapter.id}/questions${sidParam}`);
        if (active) {
          setQuestions(res.data || []);
          sessionStartRef.current = Date.now();
          questionStartRef.current = Date.now();
        }
      } catch (err) {
        console.error('Failed to load questions:', err);
        if (active) {
          setErrorMsg(err.response?.data?.detail || 'Failed to load questions for this deck.');
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    loadQuestions();
    return () => {
      active = false;
    };
  }, [chapter?.id, customQuestions, student?.id]);

  const currentQuestion = questions[currentIndex];

  const qType = (currentQuestion?.question_type || 'MCQ').toUpperCase();
  const qMeta = currentQuestion?.metadata_json || {};
  const availableTiles = qMeta.word_tiles || currentQuestion?.options || [];
  const matchPairsList = Array.isArray(qMeta.pairs) ? qMeta.pairs : [];
  const rightChoices = Array.isArray(qMeta.right_choices)
    ? qMeta.right_choices
    : matchPairsList.map((p) => p.right);
  const pairsJoined = matchPairsList
    .map((p) => `${p.left}=${matchedPairs[p.left] || ''}`)
    .join('; ');

  const sentenceJoined = orderedTileIndices.map((idx) => availableTiles[idx]).join(' ');
  const customAnswerText =
    qType === 'SENTENCE_ORDER'
      ? sentenceJoined
      : qType === 'TYPED_WORD'
      ? typedAnswer
      : qType === 'MATCH_PAIRS'
      ? pairsJoined
      : '';
  const canCheck =
    qType === 'SENTENCE_ORDER'
      ? orderedTileIndices.length > 0
      : qType === 'TYPED_WORD'
      ? typedAnswer.trim().length > 0
      : qType === 'MATCH_PAIRS'
      ? matchPairsList.length > 0 && Object.keys(matchedPairs).length === matchPairsList.length
      : selectedOptionIndex !== null;

  const isInteractive = qType === 'SENTENCE_ORDER' || qType === 'TYPED_WORD' || qType === 'MATCH_PAIRS';

  const submitExam = useCallback(async (finalAnswers) => {
    setIsSubmitting(true);
    const totalDuration = Math.max(1, Math.round((Date.now() - (sessionStartRef.current || Date.now())) / 1000));

    try {
      const res = await axiosClient.post('/exams/submit', {
        student_id: student?.id || 1,
        chapter_id: chapter.id,
        total_duration_seconds: totalDuration,
        answers: finalAnswers,
      });

      if (res.data) onCompleteTest(res.data);
    } catch (err) {
      console.error('Failed to submit test:', err);
    } finally {
      setIsSubmitting(false);
    }
  }, [chapter, onCompleteTest, student]);

  // 1. Student checks answer
  const handleCheckAnswer = useCallback(() => {
    if (!canCheck || !currentQuestion) return;
    setHasAnswered(true);
    setIsSkipped(false);
    const timeSpent = Math.max(1, Math.round((Date.now() - (questionStartRef.current || Date.now())) / 1000));
    setAnswers((prev) => [
      ...prev,
      {
        question_id: currentQuestion.id,
        selected_option_index: isInteractive ? null : selectedOptionIndex,
        selected_answer: isInteractive ? customAnswerText : currentQuestion.options[selectedOptionIndex],
        time_spent_seconds: timeSpent,
      },
    ]);
  }, [canCheck, currentQuestion, customAnswerText, isInteractive, selectedOptionIndex]);

  // 2. Student skips question
  const handleSkipQuestion = useCallback(() => {
    if (!currentQuestion) return;
    setHasAnswered(true);
    setIsSkipped(true);
    setSelectedOptionIndex(null);
    setTypedAnswer('');
    setOrderedTileIndices([]);
    setSelectedLeftPair(null);
    setMatchedPairs({});
    const timeSpent = Math.max(1, Math.round((Date.now() - (questionStartRef.current || Date.now())) / 1000));
    setAnswers((prev) => [
      ...prev,
      {
        question_id: currentQuestion.id,
        selected_option_index: null,
        selected_answer: null,
        time_spent_seconds: timeSpent,
      },
    ]);
  }, [currentQuestion]);

  // 3. Move forward or submit
  const handleNextQuestion = useCallback(() => {
    if (!currentQuestion || isSubmitting) return;
    const nextIdx = currentIndex + 1;

    if (nextIdx < questions.length) {
      setSelectedOptionIndex(null);
      setTypedAnswer('');
      setOrderedTileIndices([]);
      setSelectedLeftPair(null);
      setMatchedPairs({});
      setHasAnswered(false);
      setIsSkipped(false);
      setCurrentIndex(nextIdx);
    } else {
      const currentAns = {
        question_id: currentQuestion.id,
        selected_option_index: isSkipped || isInteractive ? null : selectedOptionIndex,
        selected_answer: isSkipped
          ? null
          : isInteractive
          ? customAnswerText
          : selectedOptionIndex === null
          ? null
          : currentQuestion.options[selectedOptionIndex],
      };

      const alreadyRecorded = answers.some((a) => a.question_id === currentQuestion.id);
      const finalPayload = alreadyRecorded ? answers : [...answers, currentAns];

      submitExam(finalPayload);
    }
  }, [answers, currentIndex, currentQuestion, customAnswerText, isInteractive, isSkipped, isSubmitting, questions.length, selectedOptionIndex, submitExam]);

  // Keyboard shortcuts: 1-4 to select MCQ options, Enter to check / advance
  useEffect(() => {
    const onKeyDown = (e) => {
      if (showExitModal || loading || !currentQuestion) return;
      const tag = e.target?.tagName?.toUpperCase();
      if (!hasAnswered && !isInteractive && ['1', '2', '3', '4'].includes(e.key)) {
        const idx = Number(e.key) - 1;
        if (idx < (currentQuestion.options || []).length) {
          e.preventDefault();
          setSelectedOptionIndex(idx);
        }
      } else if (e.key === 'Enter') {
        if (tag === 'BUTTON') return;
        if (!hasAnswered && canCheck) {
          e.preventDefault();
          handleCheckAnswer();
        } else if (hasAnswered && !isSubmitting) {
          e.preventDefault();
          handleNextQuestion();
        }
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [canCheck, currentQuestion, handleCheckAnswer, handleNextQuestion, hasAnswered, isInteractive, isSubmitting, loading, showExitModal]);

  if (loading) {
    return (
      <div style={{ maxWidth: '850px', margin: '4rem auto', textAlign: 'center' }}>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: '1.1rem', fontWeight: 700 }}>
          Loading flashcard questions...
        </p>
      </div>
    );
  }

  if (errorMsg) {
    return (
      <div style={{ maxWidth: '640px', margin: '4rem auto', textAlign: 'center', padding: '0 1.5rem' }}>
        <div className="card-tactile" style={{ padding: '2.5rem' }}>
          <p style={{ color: 'var(--color-danger)', fontWeight: 700, marginBottom: '1.25rem' }}>{errorMsg}</p>
          <div style={{ display: 'flex', gap: '10px', justifyContent: 'center' }}>
            {onExit && (
              <button
                type="button"
                onClick={onExit}
                className="btn-tactile btn-secondary"
                style={{ padding: '10px 20px' }}
              >
                ← Back to Dashboard
              </button>
            )}
            <button
              type="button"
              onClick={() => setErrorMsg('')}
              className="btn-tactile btn-primary"
              style={{ padding: '10px 20px' }}
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (questions.length === 0) {
    return (
      <div style={{ maxWidth: '640px', margin: '4rem auto', padding: '0 1.5rem' }}>
        <div className="card-tactile" style={{ padding: '3rem', textAlign: 'center' }}>
          <h3 style={{ margin: '0 0 0.75rem 0', fontWeight: 800 }}>No Active Questions</h3>
          <p style={{ color: 'var(--color-text-secondary)', marginBottom: '1.5rem' }}>
            This deck does not have any active questions approved yet.
          </p>
          {onExit && (
            <button type="button" onClick={onExit} className="btn-tactile btn-primary" style={{ padding: '11px 22px' }}>
              ← Back to Dashboard
            </button>
          )}
        </div>
      </div>
    );
  }

  const progressPercent = Math.round(((currentIndex + 1) / questions.length) * 100);

  let targetIndex = currentQuestion.correct_option_index;
  if (targetIndex === undefined || targetIndex === null) {
    targetIndex = currentQuestion.options.findIndex(
      (opt) => opt.trim() === (currentQuestion.correct_answer || '').trim()
    );
  }

  const isCorrect = !isSkipped && evaluateLocalAnswer(currentQuestion, selectedOptionIndex, customAnswerText);
  const showExplanation = hasAnswered && !isCorrect;
  const correctAnswerText =
    !isInteractive && targetIndex >= 0
      ? currentQuestion.options[targetIndex]
      : currentQuestion.correct_answer || '';

  return (
    <div style={{ maxWidth: '960px', margin: '1.5rem auto', padding: '0 1.25rem 3.5rem' }}>
      {/* Top Bar: Exit + Live Pills */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap', gap: '10px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {onExit && (
            <button
              type="button"
              onClick={() => setShowExitModal(true)}
              className="btn-tactile btn-secondary"
              style={{ padding: '8px 14px', fontSize: '0.84rem' }}
            >
              <X size={16} /> Exit Quiz
            </button>
          )}
          {isMistakesMode && (
            <span style={{
              display: 'inline-flex', alignItems: 'center', gap: '5px',
              padding: '5px 12px', borderRadius: '999px',
              background: '#FEF3C7', border: '1.5px solid #FDE68A',
              color: '#B45309', fontSize: '0.78rem', fontWeight: 800,
            }}>
              <Target size={14} /> Mistakes Practice
            </span>
          )}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <span style={{
            display: 'inline-flex', alignItems: 'center', gap: '5px',
            padding: '5px 12px', borderRadius: '999px',
            background: '#F1F5F9', color: '#334155', fontSize: '0.8rem', fontWeight: 800,
          }}>
            <Clock size={14} /> {formatTimer(elapsedSeconds)}
          </span>
          {currentQuestion.difficulty && (
            <span style={{
              padding: '5px 12px', borderRadius: '999px',
              background: currentQuestion.difficulty === 'Hard' ? '#FEE2E2' : currentQuestion.difficulty === 'Easy' ? '#DCFCE7' : '#FEF3C7',
              color: currentQuestion.difficulty === 'Hard' ? '#B91C1C' : currentQuestion.difficulty === 'Easy' ? '#15803D' : '#B45309',
              fontSize: '0.78rem', fontWeight: 800,
            }}>
              {currentQuestion.difficulty}
            </span>
          )}
          {currentQuestion.is_generated && (
            <span style={{
              display: 'inline-flex', alignItems: 'center', gap: '4px',
              padding: '5px 11px', borderRadius: '999px',
              background: '#ECFEFF', border: '1.5px solid #A5F3FC',
              color: '#0E7490', fontSize: '0.76rem', fontWeight: 800,
            }}>
              <Sparkles size={13} /> Fresh
            </span>
          )}
          <span style={{
            padding: '5px 12px', borderRadius: '999px',
            background: '#EEF2FF', color: 'var(--color-primary)', fontSize: '0.8rem', fontWeight: 800,
          }}>
            Q {currentIndex + 1} / {questions.length}
          </span>
        </div>
      </div>

      {/* Progress Bar */}
      <div style={{ marginBottom: '1.5rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
          <span style={{ fontSize: '0.88rem', fontWeight: 800, color: 'var(--color-text-secondary)' }}>
            {chapter?.name}
          </span>
          <span style={{ fontSize: '0.82rem', fontWeight: 800, color: 'var(--color-primary)' }}>
            {progressPercent}%
          </span>
        </div>
        <div style={{ height: '12px', background: 'var(--bg-muted)', borderRadius: '999px', overflow: 'hidden', border: '1px solid var(--border-color)' }}>
          <div style={{ height: '100%', width: `${progressPercent}%`, background: 'var(--color-primary)', borderRadius: '999px', transition: 'width 0.3s ease' }} />
        </div>
      </div>

      {/* Main Flashcard Container */}
      <div className="card-tactile" style={{ padding: '2rem 1.75rem', animation: 'fadeIn 0.2s ease' }}>
        <h3 style={{ margin: '0 0 0.75rem 0', fontSize: '1.35rem', fontWeight: 800, lineHeight: 1.4, color: 'var(--color-text-dark)' }}>
          {currentQuestion.text}
        </h3>

        {(qMeta.transliteration || qMeta.audio_text) && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap', marginBottom: '1.25rem' }}>
            {qMeta.transliteration && (
              <span style={{ fontSize: '0.98rem', color: 'var(--color-primary)', fontWeight: 700 }}>
                ({qMeta.transliteration})
              </span>
            )}
            {qMeta.audio_text && (
              <button
                type="button"
                onClick={() => speakText(qMeta.audio_text, qMeta.audio_lang || 'en-US')}
                className="btn-tactile"
                style={{
                  padding: '6px 14px', borderRadius: '999px',
                  borderColor: '#BFDBFE', background: '#EFF6FF', color: '#1D4ED8', fontSize: '0.84rem',
                }}
              >
                <Volume2 size={15} /> Listen
              </button>
            )}
          </div>
        )}
        {!qMeta.transliteration && !qMeta.audio_text && <div style={{ marginBottom: '0.75rem' }} />}

        {/* Two-Column Responsive Layout */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: showExplanation ? 'repeat(auto-fit, minmax(300px, 1fr))' : '1fr',
            gap: '22px',
            alignItems: 'start',
            marginBottom: '1.75rem',
          }}
        >
          {qType === 'SENTENCE_ORDER' ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', width: '100%' }}>
              <div
                style={{
                  minHeight: '68px',
                  padding: '14px',
                  borderRadius: '16px',
                  border: hasAnswered
                    ? isCorrect ? '2px solid var(--color-success)' : '2px solid var(--color-danger)'
                    : '2px dashed #CBD5E1',
                  background: hasAnswered ? (isCorrect ? '#ECFDF5' : '#FEF2F2') : '#F8FAFC',
                  display: 'flex',
                  flexWrap: 'wrap',
                  gap: '8px',
                  alignItems: 'center',
                }}
              >
                {orderedTileIndices.length === 0 ? (
                  <span style={{ color: 'var(--color-text-muted)', fontSize: '0.92rem', fontWeight: 600 }}>
                    Tap words below in order to build the sentence...
                  </span>
                ) : (
                  orderedTileIndices.map((tileIdx, pos) => (
                    <button
                      key={`${tileIdx}-${pos}`}
                      type="button"
                      disabled={hasAnswered}
                      onClick={() => setOrderedTileIndices((prev) => prev.filter((_, p) => p !== pos))}
                      className="btn-tactile btn-secondary"
                      style={{ padding: '8px 14px', borderRadius: '12px', borderColor: 'var(--color-primary)', fontSize: '0.95rem' }}
                    >
                      {availableTiles[tileIdx]}
                    </button>
                  ))
                )}
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                {availableTiles.map((tile, tileIdx) => {
                  const used = orderedTileIndices.includes(tileIdx);
                  return (
                    <button
                      key={tileIdx}
                      type="button"
                      disabled={hasAnswered || used}
                      onClick={() => setOrderedTileIndices((prev) => [...prev, tileIdx])}
                      className="btn-tactile btn-secondary"
                      style={{
                        padding: '9px 15px',
                        borderRadius: '12px',
                        background: used ? '#E2E8F0' : '#fff',
                        color: used ? '#94A3B8' : 'var(--color-text-dark)',
                        fontSize: '0.95rem',
                      }}
                    >
                      {tile}
                    </button>
                  );
                })}
              </div>
            </div>
          ) : qType === 'TYPED_WORD' ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', width: '100%' }}>
              <input
                type="text"
                disabled={hasAnswered}
                value={typedAnswer}
                onChange={(e) => setTypedAnswer(e.target.value)}
                placeholder="Type your answer here..."
                style={{
                  width: '100%',
                  padding: '14px 16px',
                  fontSize: '1.1rem',
                  fontWeight: 700,
                  borderRadius: 'var(--input-radius)',
                  border: hasAnswered
                    ? isCorrect ? '2px solid var(--color-success)' : '2px solid var(--color-danger)'
                    : '2px solid var(--border-color)',
                  background: hasAnswered ? (isCorrect ? '#ECFDF5' : '#FEF2F2') : '#fff',
                }}
              />
              {Array.isArray(qMeta.char_chips) && qMeta.char_chips.length > 0 && !hasAnswered && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                  {qMeta.char_chips.map((ch, i) => (
                    <button
                      key={i}
                      type="button"
                      onClick={() => setTypedAnswer((prev) => prev + ch)}
                      className="btn-tactile btn-secondary"
                      style={{ padding: '6px 14px', borderRadius: '10px', fontSize: '0.95rem' }}
                    >
                      {ch}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : qType === 'MATCH_PAIRS' ? (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', width: '100%' }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <span style={{ fontSize: '0.78rem', fontWeight: 800, color: 'var(--color-text-secondary)' }}>WORD</span>
                {matchPairsList.map((p, i) => {
                  const isSel = selectedLeftPair === p.left;
                  const paired = matchedPairs[p.left];
                  return (
                    <button
                      key={i}
                      type="button"
                      disabled={hasAnswered}
                      onClick={() => setSelectedLeftPair(p.left)}
                      className="option-tactile"
                      style={{
                        padding: '10px 12px',
                        textAlign: 'left',
                        borderColor: isSel ? 'var(--color-primary)' : paired ? 'var(--color-success)' : 'var(--border-color)',
                        background: isSel ? '#EEF2FF' : paired ? '#ECFDF5' : '#fff',
                        fontWeight: 700,
                        cursor: hasAnswered ? 'default' : 'pointer',
                      }}
                    >
                      <div>{p.left}</div>
                      {paired && <div style={{ fontSize: '0.78rem', color: '#047857', marginTop: '2px' }}>→ {paired}</div>}
                    </button>
                  );
                })}
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <span style={{ fontSize: '0.78rem', fontWeight: 800, color: 'var(--color-text-secondary)' }}>MEANING</span>
                {rightChoices.map((rText, i) => (
                  <button
                    key={i}
                    type="button"
                    disabled={hasAnswered || !selectedLeftPair}
                    onClick={() => {
                      if (!selectedLeftPair) return;
                      setMatchedPairs((prev) => ({ ...prev, [selectedLeftPair]: rText }));
                      setSelectedLeftPair(null);
                    }}
                    className="option-tactile"
                    style={{
                      padding: '10px 12px',
                      textAlign: 'left',
                      background: selectedLeftPair ? '#FFFBEB' : '#fff',
                      fontWeight: 700,
                      cursor: hasAnswered || !selectedLeftPair ? 'default' : 'pointer',
                    }}
                  >
                    {rText}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', width: '100%' }}>
              {currentQuestion.options.map((option, idx) => {
                const isSelected = selectedOptionIndex === idx;
                const isAnswerTarget = idx === targetIndex;

                let optionBg = isSelected ? '#EEF2FF' : '#FFFFFF';
                let optionBorder = isSelected ? 'var(--color-primary)' : 'var(--border-color)';
                let optionTextColor = isSelected ? '#312E81' : 'var(--color-text-dark)';
                let badgeBg = isSelected ? 'var(--color-primary)' : '#F1F5F9';
                let badgeColor = isSelected ? '#fff' : '#475569';

                if (hasAnswered) {
                  if (isAnswerTarget) {
                    optionBg = '#ECFDF5';
                    optionBorder = 'var(--color-success)';
                    optionTextColor = '#065F46';
                    badgeBg = 'var(--color-success)';
                    badgeColor = '#fff';
                  } else if (isSelected && !isAnswerTarget) {
                    optionBg = '#FEF2F2';
                    optionBorder = 'var(--color-danger)';
                    optionTextColor = '#991B1B';
                    badgeBg = 'var(--color-danger)';
                    badgeColor = '#fff';
                  } else {
                    optionBg = '#FFFFFF';
                    optionBorder = 'var(--border-color)';
                    optionTextColor = 'var(--color-text-muted)';
                  }
                }

                return (
                  <button
                    key={idx}
                    type="button"
                    disabled={hasAnswered}
                    onClick={() => setSelectedOptionIndex(idx)}
                    className="option-tactile"
                    style={{
                      width: '100%',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '14px',
                      padding: '14px 16px',
                      textAlign: 'left',
                      fontSize: '1rem',
                      fontWeight: 700,
                      color: optionTextColor,
                      background: optionBg,
                      borderColor: optionBorder,
                      cursor: hasAnswered ? 'default' : 'pointer',
                    }}
                  >
                    <span
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        width: '32px',
                        height: '32px',
                        borderRadius: '10px',
                        fontSize: '0.85rem',
                        fontWeight: 800,
                        background: badgeBg,
                        color: badgeColor,
                        flexShrink: 0,
                      }}
                    >
                      {idx + 1}
                    </span>

                    <span style={{ flex: 1, wordBreak: 'break-word' }}>{option}</span>

                    {hasAnswered && isAnswerTarget && (
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', color: '#047857', fontWeight: 800, fontSize: '0.9rem' }}>
                        <CheckCircle2 size={17} /> Correct
                      </span>
                    )}
                    {hasAnswered && isSelected && !isAnswerTarget && (
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', color: '#B91C1C', fontWeight: 800, fontSize: '0.9rem' }}>
                        <XCircle size={17} /> Incorrect
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          )}

          {/* Explanation Card */}
          {showExplanation && (
            <div
              style={{
                background: '#FFFBEB',
                border: '2px solid #FDE68A',
                borderBottomWidth: '4px',
                borderRadius: '20px',
                padding: '1.5rem',
                animation: 'fadeIn 0.25s ease',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '0.75rem' }}>
                <Lightbulb size={20} color="#D97706" />
                <h4 style={{ margin: 0, color: '#92400E', fontSize: '1.08rem', fontWeight: 800 }}>
                  Why this answer?
                </h4>
              </div>

              <div style={{ marginBottom: '1rem' }}>
                <span style={{ fontSize: '0.78rem', fontWeight: 800, color: '#B45309', textTransform: 'uppercase' }}>
                  Correct Answer:
                </span>
                <p style={{ margin: '4px 0 0 0', fontWeight: 800, color: '#047857', fontSize: '1rem' }}>
                  {!isInteractive && targetIndex >= 0 ? `Option ${targetIndex + 1} (${String.fromCharCode(65 + targetIndex)}): ` : ''}
                  {correctAnswerText}
                </p>
              </div>

              <div>
                <span style={{ fontSize: '0.78rem', fontWeight: 800, color: '#B45309', textTransform: 'uppercase' }}>
                  Explanation:
                </span>
                <p style={{ margin: '6px 0 0 0', color: '#78350F', lineHeight: 1.55, fontSize: '0.95rem', whiteSpace: 'pre-line' }}>
                  {currentQuestion.explanation && currentQuestion.explanation.trim() !== ''
                    ? currentQuestion.explanation
                    : 'Review the question concept to understand the correct option.'}
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Correct Answer Banner */}
        {hasAnswered && isCorrect && (
          <div
            style={{
              padding: '1rem 1.25rem',
              borderRadius: '16px',
              marginBottom: '1.5rem',
              background: '#ECFDF5',
              border: '2px solid #A7F3D0',
              display: 'flex',
              alignItems: 'center',
              gap: '10px',
              animation: 'popIn 0.25s ease',
            }}
          >
            <CheckCircle2 size={22} color="#059669" />
            <strong style={{ color: '#065F46', fontSize: '1rem', fontWeight: 800 }}>
              Well done! That is correct.
            </strong>
          </div>
        )}

        {/* Controls */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
          {!hasAnswered ? (
            <>
              <button
                type="button"
                onClick={handleSkipQuestion}
                className="btn-tactile btn-secondary"
                style={{ padding: '12px 20px', fontSize: '0.92rem' }}
              >
                <SkipForward size={16} /> Skip
              </button>

              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                {!isInteractive && (
                  <span style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--color-text-muted)' }}>
                    Keys: 1–4 &amp; Enter
                  </span>
                )}
                <button
                  type="button"
                  disabled={!canCheck}
                  onClick={handleCheckAnswer}
                  className={`btn-tactile ${canCheck ? 'btn-success' : 'btn-secondary'}`}
                  style={{ padding: '12px 28px', fontSize: '1rem' }}
                >
                  Check Answer
                </button>
              </div>
            </>
          ) : (
            <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--color-text-muted)' }}>
                Press Enter to continue
              </span>
              <button
                type="button"
                disabled={isSubmitting}
                onClick={handleNextQuestion}
                className="btn-tactile btn-primary"
                style={{ padding: '12px 28px', fontSize: '1rem' }}
              >
                {isSubmitting
                  ? 'Submitting...'
                  : currentIndex + 1 === questions.length
                  ? 'Finish & View Results'
                  : 'Next Question'}
                <ArrowRight size={17} />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Exit Confirmation Modal */}
      {showExitModal && (
        <div style={{
          position: 'fixed', inset: 0, backgroundColor: 'rgba(15, 23, 42, 0.55)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '1rem',
        }}>
          <div className="card-tactile" style={{ maxWidth: '400px', width: '100%', padding: '2rem', textAlign: 'center', animation: 'popIn 0.2s ease' }}>
            <h3 style={{ margin: '0 0 8px 0', fontSize: '1.25rem', fontWeight: 800 }}>Leave this practice deck?</h3>
            <p style={{ margin: '0 0 1.5rem 0', fontSize: '0.92rem', color: 'var(--color-text-secondary)' }}>
              Your answers in this active session have not been submitted yet.
            </p>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              <button
                type="button"
                onClick={() => setShowExitModal(false)}
                className="btn-tactile btn-secondary"
                style={{ padding: '11px' }}
              >
                Keep Practicing
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowExitModal(false);
                  onExit?.();
                }}
                className="btn-tactile btn-danger"
                style={{ padding: '11px' }}
              >
                Exit Quiz
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
