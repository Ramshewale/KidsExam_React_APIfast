import { useState } from 'react';
import { ArrowLeft, BookOpen, CheckCircle2, Clock, Target, Trophy, XCircle } from 'lucide-react';
import axiosClient from '../api/axiosClient';

const CONFETTI_COLORS = ['#4F46E5', '#10B981', '#F59E0B', '#EC4899', '#06B6D4', '#8B5CF6'];

export default function ResultView({
  result,
  student,
  chapter,
  isMistakesMode = false,
  onPracticeAgain,
  onPracticeMistakes,
}) {
  const [loadingMistakes, setLoadingMistakes] = useState(false);
  const [mistakesError, setMistakesError] = useState('');

  const score = Number(result?.score ?? 0);
  const total = Number(result?.total_questions ?? 0);
  const rawPercentage = result?.percentage ?? (total > 0 ? (score / total) * 100 : 0);
  const percentage = Math.round(Number(rawPercentage));
  const durationSeconds = Number(result?.duration_seconds ?? 0);
  const breakdown = Array.isArray(result?.breakdown) ? result.breakdown : [];
  const missedCount = breakdown.length > 0
    ? breakdown.filter((b) => !b.is_correct).length
    : Math.max(0, total - score);

  const isCelebration = percentage >= 70;
  const mins = Math.floor(durationSeconds / 60);
  const secs = durationSeconds % 60;
  const durationLabel = mins > 0 ? `${mins}m ${secs}s` : `${secs}s`;

  const handlePracticeMistakes = async () => {
    if (!chapter?.id || !student?.id) return;
    setLoadingMistakes(true);
    setMistakesError('');
    try {
      const res = await axiosClient.post(
        `/exams/chapters/${chapter.id}/mistakes-deck?student_id=${student.id}`
      );
      const qs = Array.isArray(res.data?.questions) ? res.data.questions : [];
      if (qs.length === 0) {
        setMistakesError(res.data?.message || 'No mistakes found to practice!');
      } else {
        onPracticeMistakes?.(qs, chapter);
      }
    } catch (err) {
      setMistakesError(err.response?.data?.detail || 'Could not load mistakes deck.');
    } finally {
      setLoadingMistakes(false);
    }
  };

  return (
    <div style={{ maxWidth: '820px', margin: '2rem auto', padding: '0 1.25rem 3.5rem' }}>
      {/* Score Summary Card */}
      <div
        className="card-tactile"
        style={{
          padding: '2.5rem 2rem',
          textAlign: 'center',
          marginBottom: '2rem',
          position: 'relative',
          overflow: 'hidden',
          animation: 'popIn 0.3s ease',
        }}
      >
        {/* Lightweight CSS Confetti Burst on >= 70% */}
        {isCelebration &&
          Array.from({ length: 14 }).map((_, i) => (
            <span
              key={i}
              className="confetti-piece"
              style={{
                left: `${6 + ((i * 7) % 88)}%`,
                top: `${(i % 3) * 8}px`,
                backgroundColor: CONFETTI_COLORS[i % CONFETTI_COLORS.length],
                animationDelay: `${(i % 5) * 0.12}s`,
              }}
            />
          ))}

        <div
          style={{
            width: '72px',
            height: '72px',
            borderRadius: '22px',
            background: isCelebration ? '#FEF3C7' : '#EEF2FF',
            border: `2px solid ${isCelebration ? '#FDE68A' : '#C7D2FE'}`,
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            marginBottom: '1rem',
          }}
        >
          {isCelebration ? <Trophy size={36} color="#D97706" /> : <BookOpen size={36} color="#4F46E5" />}
        </div>

        <h2 style={{ margin: '0 0 6px 0', fontSize: '1.9rem', fontWeight: 900, color: 'var(--color-text-dark)' }}>
          {isCelebration ? 'Great Job!' : 'Keep Practicing!'}
        </h2>

        <p style={{ color: 'var(--color-text-secondary)', margin: '0 0 1.5rem 0', fontSize: '1.02rem' }}>
          You scored <strong>{score}</strong> out of <strong>{total}</strong> questions.
        </p>

        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '18px',
            padding: '14px 28px',
            borderRadius: '20px',
            background: '#F8FAFC',
            border: '2px solid var(--border-color)',
          }}
        >
          <span
            style={{
              fontSize: '2.25rem',
              fontWeight: 900,
              color: isCelebration ? 'var(--color-success)' : 'var(--color-warning)',
            }}
          >
            {percentage}%
          </span>
          {durationSeconds > 0 && (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', fontSize: '0.9rem', fontWeight: 700, color: 'var(--color-text-secondary)' }}>
              <Clock size={16} /> {durationLabel}
            </span>
          )}
        </div>

        {mistakesError && (
          <p style={{ color: 'var(--color-danger)', fontWeight: 700, fontSize: '0.88rem', marginTop: '1rem' }}>
            {mistakesError}
          </p>
        )}

        <div style={{ marginTop: '2rem', display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap' }}>
          {missedCount > 0 && !isMistakesMode && chapter?.id && student?.id && onPracticeMistakes && (
            <button
              type="button"
              disabled={loadingMistakes}
              onClick={handlePracticeMistakes}
              className="btn-tactile btn-warning"
              style={{ padding: '12px 24px', fontSize: '0.98rem' }}
            >
              <Target size={17} />
              {loadingMistakes ? 'Loading Mistakes...' : `Practice My Mistakes (${missedCount})`}
            </button>
          )}

          <button
            type="button"
            onClick={onPracticeAgain}
            className="btn-tactile btn-primary"
            style={{ padding: '12px 26px', fontSize: '0.98rem' }}
          >
            <ArrowLeft size={17} /> Back to Dashboard
          </button>
        </div>
      </div>

      {/* Review Breakdown */}
      {breakdown.length > 0 && (
        <div className="card-tactile" style={{ padding: '1.75rem' }}>
          <h3 style={{ margin: '0 0 1.25rem 0', fontSize: '1.25rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>
            Review Summary
          </h3>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {breakdown.map((item, idx) => {
              const isItemCorrect = Boolean(item.is_correct);

              return (
                <div
                  key={idx}
                  style={{
                    padding: '1.15rem 1.25rem',
                    borderRadius: '16px',
                    border: `2px solid ${isItemCorrect ? '#A7F3D0' : '#FECACA'}`,
                    background: isItemCorrect ? '#ECFDF5' : '#FEF2F2',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                    <span style={{ fontWeight: 800, fontSize: '0.92rem' }}>Question {idx + 1}</span>
                    <span
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '4px',
                        fontWeight: 800,
                        fontSize: '0.84rem',
                        color: isItemCorrect ? '#047857' : '#B91C1C',
                      }}
                    >
                      {isItemCorrect ? <><CheckCircle2 size={15} /> Correct</> : <><XCircle size={15} /> Incorrect / Skipped</>}
                    </span>
                  </div>

                  <p style={{ margin: '0 0 8px 0', fontSize: '1rem', fontWeight: 700, color: 'var(--color-text-dark)' }}>
                    {item.question_text || `Question #${item.question_id}`}
                  </p>

                  <div style={{ fontSize: '0.88rem', color: 'var(--color-text-secondary)' }}>
                    Your answer: <strong>{item.selected_answer || 'Skipped'}</strong> | Correct answer:{' '}
                    <strong style={{ color: '#047857' }}>{item.correct_answer}</strong>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
