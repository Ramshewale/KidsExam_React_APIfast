import { useState, useEffect } from 'react';
import axiosClient from '../api/axiosClient';
import { speakText } from '../utils/speech';

export default function GrammarLessonView({ student, chapter, onBack, onStartPractice }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [showTranslit, setShowTranslit] = useState(true);

  useEffect(() => {
    if (!chapter?.id) return;
    let active = true;
    const loadLesson = async () => {
      const q = student?.id ? `?student_id=${student.id}` : '';
      try {
        const res = await axiosClient.get(`/languages/chapters/${chapter.id}/learn${q}`);
        if (active) {
          setData(res.data);
          setErrorMsg('');
        }
      } catch (err) {
        if (active) {
          setErrorMsg(err.response?.data?.detail || 'Failed to load grammar lesson.');
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    loadLesson();
    return () => {
      active = false;
    };
  }, [chapter?.id, student?.id]);

  if (loading) {
    return (
      <div style={{ maxWidth: '820px', margin: '3rem auto', textAlign: 'center', padding: '0 1.5rem' }}>
        <p style={{ color: 'var(--color-text-secondary)' }}>Loading grammar lesson...</p>
      </div>
    );
  }

  if (errorMsg) {
    return (
      <div style={{ maxWidth: '820px', margin: '3rem auto', textAlign: 'center', padding: '0 1.5rem' }}>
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
          ← Back
        </button>
      </div>
    );
  }

  const lesson = data?.lesson_content || {};
  const rules = Array.isArray(lesson.rules) ? lesson.rules : [];
  const tables = Array.isArray(lesson.tables) ? lesson.tables : [];
  const examples = Array.isArray(lesson.examples) ? lesson.examples : [];
  const tips = Array.isArray(lesson.tips) ? lesson.tips : [];
  const speechLang = data?.speech_lang || 'en-US';

  return (
    <div style={{ maxWidth: '900px', margin: '2rem auto', padding: '0 1.5rem 4rem' }}>
      {/* Top Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '10px' }}>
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
          ← Back to {data?.language_name || 'Language Studio'}
        </button>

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
      </div>

      {/* Lesson Hero Card */}
      <div
        style={{
          background: 'var(--bg-card)',
          borderRadius: 'var(--card-radius)',
          border: '1px solid var(--border-color)',
          boxShadow: 'var(--card-shadow)',
          padding: '2.25rem 2rem',
          marginBottom: '1.75rem',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
          <span style={{ fontSize: '1.6rem' }}>{data?.flag || '📘'}</span>
          <span style={{ fontSize: '0.8rem', fontWeight: 800, color: 'var(--color-primary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            {data?.language_name} Grammar Mini-Lesson
          </span>
        </div>
        <h2 style={{ margin: '0 0 10px 0', fontSize: '1.75rem', color: 'var(--color-text-dark)' }}>
          {lesson.title || data?.chapter_name}
        </h2>
        {lesson.summary && (
          <p style={{ margin: 0, fontSize: '1.02rem', lineHeight: 1.6, color: 'var(--color-text-secondary)' }}>
            {lesson.summary}
          </p>
        )}
      </div>

      {/* Core Rules */}
      {rules.length > 0 && (
        <div style={{ marginBottom: '1.75rem' }}>
          <h3 style={{ margin: '0 0 12px 0', fontSize: '1.2rem' }}>📌 Key Grammar Rules</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '14px' }}>
            {rules.map((r, idx) => (
              <div
                key={idx}
                style={{
                  background: 'var(--bg-card)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '18px',
                  padding: '1.25rem',
                }}
              >
                <h4 style={{ margin: '0 0 6px 0', color: 'var(--color-primary)', fontSize: '1rem' }}>
                  {idx + 1}. {r.heading}
                </h4>
                <p style={{ margin: 0, fontSize: '0.92rem', lineHeight: 1.55, color: 'var(--color-text-dark)' }}>
                  {r.detail}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Comparison / Reference Tables */}
      {tables.map((tbl, tIdx) => (
        <div
          key={tIdx}
          style={{
            background: 'var(--bg-card)',
            border: '1px solid var(--border-color)',
            borderRadius: '18px',
            overflow: 'hidden',
            marginBottom: '1.75rem',
          }}
        >
          {tbl.title && (
            <div style={{ padding: '12px 18px', background: 'var(--bg-muted)', borderBottom: '1px solid var(--border-color)', fontWeight: 700 }}>
              {tbl.title}
            </div>
          )}
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
              {Array.isArray(tbl.headers) && (
                <thead>
                  <tr style={{ background: '#F8FAFC', borderBottom: '1px solid var(--border-color)', fontSize: '0.82rem', color: '#475569' }}>
                    {tbl.headers.map((h, hIdx) => (
                      <th key={hIdx} style={{ padding: '11px 16px' }}>{h}</th>
                    ))}
                  </tr>
                </thead>
              )}
              <tbody>
                {(tbl.rows || []).map((row, rIdx) => (
                  <tr key={rIdx} style={{ borderBottom: '1px solid var(--border-color)', fontSize: '0.92rem' }}>
                    {row.map((cell, cIdx) => (
                      <td key={cIdx} style={{ padding: '11px 16px', fontWeight: cIdx === 0 ? 700 : 500 }}>
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}

      {/* Annotated Examples */}
      {examples.length > 0 && (
        <div style={{ marginBottom: '1.75rem' }}>
          <h3 style={{ margin: '0 0 12px 0', fontSize: '1.2rem' }}>💬 Examples in Context</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {examples.map((ex, idx) => (
              <div
                key={idx}
                style={{
                  background: '#F8FAFC',
                  border: '1px solid #E2E8F0',
                  borderRadius: '14px',
                  padding: '1rem 1.25rem',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: '12px',
                  flexWrap: 'wrap',
                }}
              >
                <div>
                  <div style={{ fontSize: '1.08rem', fontWeight: 700, color: 'var(--color-text-dark)' }}>
                    {ex.sentence}
                  </div>
                  {showTranslit && ex.transliteration && (
                    <div style={{ fontSize: '0.88rem', color: 'var(--color-primary)', marginTop: '2px' }}>
                      {ex.transliteration}
                    </div>
                  )}
                  <div style={{ fontSize: '0.9rem', color: 'var(--color-text-secondary)', marginTop: '2px' }}>
                    {ex.translation}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => speakText(ex.sentence, speechLang)}
                  style={{
                    padding: '6px 12px',
                    borderRadius: '10px',
                    border: '1px solid #BFDBFE',
                    background: '#EFF6FF',
                    color: '#1D4ED8',
                    fontWeight: 700,
                    fontSize: '0.82rem',
                    cursor: 'pointer',
                  }}
                >
                  🔊 Listen
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Common Mistakes / Tips */}
      {tips.length > 0 && (
        <div
          style={{
            background: '#FFFBEB',
            border: '1.5px solid #FDE68A',
            borderRadius: '18px',
            padding: '1.25rem 1.5rem',
            marginBottom: '2rem',
          }}
        >
          <h4 style={{ margin: '0 0 8px 0', color: '#92400E', fontSize: '1rem' }}>💡 Watch Out! Quick Tips</h4>
          <ul style={{ margin: 0, paddingLeft: '1.25rem', color: '#78350F', lineHeight: 1.6 }}>
            {tips.map((tip, idx) => (
              <li key={idx}>{tip}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Practice CTA */}
      {data?.question_count > 0 && onStartPractice && (
        <div style={{ textAlign: 'center' }}>
          <button
            type="button"
            onClick={() => onStartPractice({ id: data.chapter_id, name: data.chapter_name })}
            style={{
              padding: '14px 34px',
              background: 'var(--color-primary)',
              color: '#fff',
              border: 'none',
              borderRadius: 'var(--button-radius)',
              fontWeight: 800,
              fontSize: '1.05rem',
              cursor: 'pointer',
              boxShadow: '0 6px 20px rgba(0, 122, 255, 0.25)',
            }}
          >
            Start Grammar Practice ({data.question_count} Questions) →
          </button>
        </div>
      )}
    </div>
  );
}
