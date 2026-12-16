import { useState, useEffect, useRef } from 'react';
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

export default function TestSession({ student, chapter, onCompleteTest }) {
  const [questions, setQuestions] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedOptionIndex, setSelectedOptionIndex] = useState(null);
  const [typedAnswer, setTypedAnswer] = useState('');
  const [orderedTileIndices, setOrderedTileIndices] = useState([]);
  const [selectedLeftPair, setSelectedLeftPair] = useState(null);
  const [matchedPairs, setMatchedPairs] = useState({});
  const [hasAnswered, setHasAnswered] = useState(false);
  const [isSkipped, setIsSkipped] = useState(false);
  const [answers, setAnswers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const sessionStartRef = useRef(0);
  const questionStartRef = useRef(0);

  useEffect(() => {
    questionStartRef.current = Date.now();
  }, [currentIndex]);

  useEffect(() => {
    if (!chapter?.id) return;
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
  }, [chapter?.id, student?.id]);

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

  // 1. Student checks answer
  const handleCheckAnswer = () => {
    if (!canCheck) return;
    setHasAnswered(true);
    setIsSkipped(false);
    const timeSpent = Math.max(1, Math.round((Date.now() - (questionStartRef.current || Date.now())) / 1000));
    const isInteractive = qType === 'SENTENCE_ORDER' || qType === 'TYPED_WORD' || qType === 'MATCH_PAIRS';
    setAnswers((prev) => [
      ...prev,
      {
        question_id: currentQuestion.id,
        selected_option_index: isInteractive ? null : selectedOptionIndex,
        selected_answer: isInteractive ? customAnswerText : currentQuestion.options[selectedOptionIndex],
        time_spent_seconds: timeSpent,
      },
    ]);
  };

  // 2. Student skips question
  const handleSkipQuestion = () => {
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
  };

  // 3. Move forward or submit
  const handleNextQuestion = () => {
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
      const isInteractive = qType === 'SENTENCE_ORDER' || qType === 'TYPED_WORD' || qType === 'MATCH_PAIRS';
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
  };

  const submitExam = async (finalAnswers) => {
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
  };

  if (loading) {
    return (
      <div style={{ maxWidth: '850px', margin: '4rem auto', textAlign: 'center' }}>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: '1.1rem' }}>
          Loading flashcard questions...
        </p>
      </div>
    );
  }

  if (errorMsg) {
    return (
      <div style={{ maxWidth: '850px', margin: '4rem auto', textAlign: 'center' }}>
        <p style={{ color: '#ef4444', fontWeight: 600 }}>{errorMsg}</p>
        <button
          onClick={() => setErrorMsg('')}
          style={{
            marginTop: '1rem',
            padding: '8px 16px',
            background: 'var(--color-primary)',
            color: '#fff',
            border: 'none',
            borderRadius: 'var(--button-radius)',
            cursor: 'pointer',
          }}
        >
          Retry
        </button>
      </div>
    );
  }

  if (questions.length === 0) {
    return (
      <div
        style={{
          maxWidth: '680px',
          margin: '4rem auto',
          background: 'var(--bg-card)',
          borderRadius: 'var(--card-radius)',
          border: '1px solid var(--border-color)',
          padding: '3rem',
          textAlign: 'center',
          boxShadow: 'var(--card-shadow)',
        }}
      >
        <h3 style={{ margin: '0 0 1rem 0' }}>No Active Questions</h3>
        <p style={{ color: 'var(--color-text-secondary)' }}>
          This deck does not have any active questions approved yet.
        </p>
      </div>
    );
  }

  const progressPercent = Math.round(((currentIndex + 1) / questions.length) * 100);

  // Target determination (Primary: index; Fallback: text search)
  let targetIndex = currentQuestion.correct_option_index;
  if (targetIndex === undefined || targetIndex === null) {
    targetIndex = currentQuestion.options.findIndex(
      (opt) => opt.trim() === (currentQuestion.correct_answer || '').trim()
    );
  }

  const isInteractive = qType === 'SENTENCE_ORDER' || qType === 'TYPED_WORD' || qType === 'MATCH_PAIRS';
  const isCorrect = !isSkipped && evaluateLocalAnswer(currentQuestion, selectedOptionIndex, customAnswerText);
  const showExplanation = hasAnswered && !isCorrect;
  const correctAnswerText =
    !isInteractive && targetIndex >= 0
      ? currentQuestion.options[targetIndex]
      : currentQuestion.correct_answer || '';

  return (
    <div style={{ maxWidth: '1000px', margin: '2rem auto', padding: '0 1.5rem 3rem' }}>
      {/* Progress Bar & Header */}
      <div style={{ marginBottom: '1.75rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
          <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--color-text-secondary)' }}>
            {chapter.name}
          </span>
          <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--color-primary)' }}>
            Question {currentIndex + 1} of {questions.length}
          </span>
        </div>
        <div
          style={{
            height: '8px',
            background: 'var(--bg-muted)',
            borderRadius: '999px',
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              height: '100%',
              width: `${progressPercent}%`,
              background: 'var(--color-primary)',
              transition: 'width 0.3s ease',
            }}
          />
        </div>
      </div>

      {/* Main Flashcard Container */}
      <div
        style={{
          background: 'var(--bg-card)',
          borderRadius: 'var(--card-radius)',
          border: '1px solid var(--border-color)',
          boxShadow: 'var(--card-shadow)',
          padding: '2.5rem 2rem',
        }}
      >
        {currentQuestion.difficulty && (
          <span
            style={{
              display: 'inline-block',
              padding: '4px 10px',
              borderRadius: '999px',
              fontSize: '0.75rem',
              fontWeight: 700,
              background: 'var(--bg-muted)',
              color: 'var(--color-text-secondary)',
              marginBottom: '1rem',
            }}
          >
            {currentQuestion.difficulty}
          </span>
        )}

        <h3
          style={{
            margin: '0 0 0.75rem 0',
            fontSize: '1.35rem',
            fontWeight: 700,
            lineHeight: 1.4,
            color: 'var(--color-text-dark)',
          }}
        >
          {currentQuestion.text}
        </h3>

        {(qMeta.transliteration || qMeta.audio_text) && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap', marginBottom: '1.5rem' }}>
            {qMeta.transliteration && (
              <span style={{ fontSize: '0.95rem', color: 'var(--color-primary)', fontWeight: 600 }}>
                ({qMeta.transliteration})
              </span>
            )}
            {qMeta.audio_text && (
              <button
                type="button"
                onClick={() => speakText(qMeta.audio_text, qMeta.audio_lang || 'en-US')}
                style={{
                  padding: '6px 14px',
                  borderRadius: '999px',
                  border: '1.5px solid #BFDBFE',
                  background: '#EFF6FF',
                  color: '#1D4ED8',
                  fontWeight: 700,
                  fontSize: '0.85rem',
                  cursor: 'pointer',
                }}
              >
                🔊 Listen
              </button>
            )}
          </div>
        )}
        {!qMeta.transliteration && !qMeta.audio_text && <div style={{ marginBottom: '1rem' }} />}

        {/* Two-Column Responsive Layout: Exercise Input on Left, Explanation Card on Right */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: showExplanation ? 'repeat(auto-fit, minmax(320px, 1fr))' : '1fr',
            gap: '24px',
            alignItems: 'start',
            marginBottom: '1.75rem',
          }}
        >
          {/* Exercise Input Column */}
          {qType === 'SENTENCE_ORDER' ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', width: '100%' }}>
              {/* Answer Tray */}
              <div
                style={{
                  minHeight: '64px',
                  padding: '14px',
                  borderRadius: '14px',
                  border: hasAnswered
                    ? isCorrect
                      ? '2px solid #16a34a'
                      : '2px solid #dc2626'
                    : '2px dashed #CBD5E1',
                  background: hasAnswered ? (isCorrect ? '#dcfce7' : '#fee2e2') : '#F8FAFC',
                  display: 'flex',
                  flexWrap: 'wrap',
                  gap: '8px',
                  alignItems: 'center',
                }}
              >
                {orderedTileIndices.length === 0 ? (
                  <span style={{ color: '#94A3B8', fontSize: '0.92rem' }}>
                    Tap words below in order to build the sentence...
                  </span>
                ) : (
                  orderedTileIndices.map((tileIdx, pos) => (
                    <button
                      key={`${tileIdx}-${pos}`}
                      type="button"
                      disabled={hasAnswered}
                      onClick={() =>
                        setOrderedTileIndices((prev) => prev.filter((_, p) => p !== pos))
                      }
                      style={{
                        padding: '8px 14px',
                        borderRadius: '10px',
                        border: '1.5px solid var(--color-primary)',
                        background: '#fff',
                        color: 'var(--color-text-dark)',
                        fontWeight: 700,
                        fontSize: '0.95rem',
                        cursor: hasAnswered ? 'default' : 'pointer',
                      }}
                    >
                      {availableTiles[tileIdx]}
                    </button>
                  ))
                )}
              </div>

              {/* Word Bank */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                {availableTiles.map((tile, tileIdx) => {
                  const used = orderedTileIndices.includes(tileIdx);
                  return (
                    <button
                      key={tileIdx}
                      type="button"
                      disabled={hasAnswered || used}
                      onClick={() => setOrderedTileIndices((prev) => [...prev, tileIdx])}
                      style={{
                        padding: '9px 15px',
                        borderRadius: '10px',
                        border: '1.5px solid var(--border-color)',
                        background: used ? '#E2E8F0' : 'var(--bg-card)',
                        color: used ? '#94A3B8' : 'var(--color-text-dark)',
                        fontWeight: 600,
                        fontSize: '0.95rem',
                        cursor: hasAnswered || used ? 'default' : 'pointer',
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
                  fontWeight: 600,
                  borderRadius: 'var(--input-radius)',
                  border: hasAnswered
                    ? isCorrect
                      ? '2px solid #16a34a'
                      : '2px solid #dc2626'
                    : '1.5px solid var(--border-color)',
                  background: hasAnswered ? (isCorrect ? '#dcfce7' : '#fee2e2') : '#fff',
                  boxSizing: 'border-box',
                }}
              />
              {Array.isArray(qMeta.char_chips) && qMeta.char_chips.length > 0 && !hasAnswered && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                  {qMeta.char_chips.map((ch, i) => (
                    <button
                      key={i}
                      type="button"
                      onClick={() => setTypedAnswer((prev) => prev + ch)}
                      style={{
                        padding: '6px 12px',
                        borderRadius: '8px',
                        border: '1px solid #CBD5E1',
                        background: '#F8FAFC',
                        fontWeight: 700,
                        cursor: 'pointer',
                      }}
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
                <span style={{ fontSize: '0.78rem', fontWeight: 700, color: '#64748b' }}>WORD</span>
                {matchPairsList.map((p, i) => {
                  const isSel = selectedLeftPair === p.left;
                  const paired = matchedPairs[p.left];
                  return (
                    <button
                      key={i}
                      type="button"
                      disabled={hasAnswered}
                      onClick={() => setSelectedLeftPair(p.left)}
                      style={{
                        padding: '10px 12px',
                        borderRadius: '10px',
                        textAlign: 'left',
                        border: isSel ? '2px solid var(--color-primary)' : '1.5px solid var(--border-color)',
                        background: isSel ? '#EFF6FF' : paired ? '#F0FDF4' : '#fff',
                        fontWeight: 700,
                        cursor: hasAnswered ? 'default' : 'pointer',
                      }}
                    >
                      <div>{p.left}</div>
                      {paired && <div style={{ fontSize: '0.78rem', color: '#15803D', marginTop: '2px' }}>→ {paired}</div>}
                    </button>
                  );
                })}
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <span style={{ fontSize: '0.78rem', fontWeight: 700, color: '#64748b' }}>MEANING</span>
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
                    style={{
                      padding: '10px 12px',
                      borderRadius: '10px',
                      textAlign: 'left',
                      border: '1.5px solid var(--border-color)',
                      background: selectedLeftPair ? '#FFFBEB' : '#fff',
                      fontWeight: 600,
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

              let optionBg = isSelected ? 'var(--bg-muted)' : 'var(--bg-card)';
              let optionBorder = isSelected ? '2px solid var(--color-primary)' : '1.5px solid var(--border-color)';
              let optionTextColor = isSelected ? 'var(--color-primary)' : 'var(--color-text-dark)';
              let badgeBg = isSelected ? 'var(--color-primary)' : 'var(--bg-muted)';
              let badgeColor = isSelected ? '#fff' : 'var(--color-text-secondary)';

              if (hasAnswered) {
                if (isAnswerTarget) {
                  optionBg = '#dcfce7';
                  optionBorder = '2px solid #16a34a';
                  optionTextColor = '#15803d';
                  badgeBg = '#16a34a';
                  badgeColor = '#fff';
                } else if (isSelected && !isAnswerTarget) {
                  optionBg = '#fee2e2';
                  optionBorder = '2px solid #dc2626';
                  optionTextColor = '#b91c1c';
                  badgeBg = '#dc2626';
                  badgeColor = '#fff';
                } else {
                  optionBg = 'var(--bg-card)';
                  optionBorder = '1.5px solid var(--border-color)';
                  optionTextColor = 'var(--color-text-muted)';
                }
              }

              return (
                <button
                  key={idx}
                  type="button"
                  disabled={hasAnswered}
                  onClick={() => setSelectedOptionIndex(idx)}
                  style={{
                    width: '100%',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '14px',
                    padding: '14px 18px',
                    textAlign: 'left',
                    fontSize: '1rem',
                    fontWeight: 600,
                    color: optionTextColor,
                    background: optionBg,
                    border: optionBorder,
                    borderRadius: 'var(--input-radius)',
                    cursor: hasAnswered ? 'default' : 'pointer',
                    transition: 'all 0.15s ease',
                  }}
                >
                  <span
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      width: '30px',
                      height: '30px',
                      borderRadius: '50%',
                      fontSize: '0.85rem',
                      fontWeight: 700,
                      background: badgeBg,
                      color: badgeColor,
                      flexShrink: 0,
                    }}
                  >
                    {String.fromCharCode(65 + idx)}
                  </span>

                  <span style={{ flex: 1, wordBreak: 'break-word' }}>{option}</span>

                  {hasAnswered && isAnswerTarget && (
                    <span style={{ color: '#16a34a', fontWeight: 800, fontSize: '0.95rem' }}>✓ Correct</span>
                  )}
                  {hasAnswered && isSelected && !isAnswerTarget && (
                    <span style={{ color: '#dc2626', fontWeight: 800, fontSize: '0.95rem' }}>✗ Incorrect</span>
                  )}
                </button>
              );
            })}
            </div>
          )}

          {/* Explanation Card (Right Side) */}
          {showExplanation && (
            <div
              style={{
                background: '#fffbeb',
                border: '1.5px solid #fef3c7',
                borderRadius: 'var(--input-radius)',
                padding: '1.5rem',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.05)',
                animation: 'fadeIn 0.25s ease-in-out',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '0.75rem' }}>
                <span style={{ fontSize: '1.4rem' }}>💡</span>
                <h4 style={{ margin: 0, color: '#92400e', fontSize: '1.1rem', fontWeight: 700 }}>
                  Why this answer?
                </h4>
              </div>

              <div style={{ marginBottom: '1rem' }}>
                <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#b45309', textTransform: 'uppercase' }}>
                  Correct Answer:
                </span>
                <p style={{ margin: '4px 0 0 0', fontWeight: 600, color: '#15803d', fontSize: '1rem' }}>
                  {!isInteractive && targetIndex >= 0 ? `Option (${String.fromCharCode(65 + targetIndex)}): ` : ''}
                  {correctAnswerText}
                </p>
              </div>

              <div>
                <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#b45309', textTransform: 'uppercase' }}>
                  Explanation:
                </span>
                <p
                  style={{
                    margin: '6px 0 0 0',
                    color: '#78350f',
                    lineHeight: 1.5,
                    fontSize: '0.95rem',
                    whiteSpace: 'pre-line',
                  }}
                >
                  {currentQuestion.explanation && currentQuestion.explanation.trim() !== ''
                    ? currentQuestion.explanation
                    : 'Review the question concept to understand the correct option.'}
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Immediate Feedback Notification for Correct Answer */}
        {hasAnswered && isCorrect && (
          <div
            style={{
              padding: '1rem 1.25rem',
              borderRadius: 'var(--input-radius)',
              marginBottom: '1.75rem',
              background: '#f0fdf4',
              border: '1.5px solid #bbf7d0',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '1.2rem' }}>🎉</span>
              <strong style={{ color: '#166534', fontSize: '1rem' }}>
                Well done! That is correct.
              </strong>
            </div>
          </div>
        )}

        {/* Controls */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          {!hasAnswered ? (
            <>
              <button
                type="button"
                onClick={handleSkipQuestion}
                style={{
                  padding: '12px 22px',
                  borderRadius: 'var(--button-radius)',
                  border: '1.5px solid var(--border-color)',
                  background: 'var(--bg-muted)',
                  color: 'var(--color-text-secondary)',
                  fontWeight: 600,
                  fontSize: '0.95rem',
                  cursor: 'pointer',
                }}
              >
                ⏭ Skip Question
              </button>

              <button
                type="button"
                disabled={!canCheck}
                onClick={handleCheckAnswer}
                style={{
                  padding: '12px 28px',
                  borderRadius: 'var(--button-radius)',
                  border: 'none',
                  background: canCheck ? 'var(--color-primary)' : 'var(--bg-muted)',
                  color: canCheck ? '#fff' : 'var(--color-text-muted)',
                  fontWeight: 700,
                  fontSize: '1rem',
                  cursor: canCheck ? 'pointer' : 'not-allowed',
                }}
              >
                Check Answer
              </button>
            </>
          ) : (
            <div style={{ width: '100%', display: 'flex', justifyContent: 'flex-end' }}>
              <button
                type="button"
                disabled={isSubmitting}
                onClick={handleNextQuestion}
                style={{
                  padding: '12px 28px',
                  borderRadius: 'var(--button-radius)',
                  border: 'none',
                  background: 'var(--color-primary)',
                  color: '#fff',
                  fontWeight: 700,
                  fontSize: '1rem',
                  cursor: isSubmitting ? 'not-allowed' : 'pointer',
                }}
              >
                {isSubmitting
                  ? 'Submitting...'
                  : currentIndex + 1 === questions.length
                  ? 'Finish & View Results'
                  : 'Next Question →'}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}