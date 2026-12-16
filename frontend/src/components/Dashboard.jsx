import { useState, useEffect } from 'react';
import axiosClient from '../api/axiosClient';
import LanguageStudio from './LanguageStudio';

export default function Dashboard({
  student,
  onStartPractice,
  onLearnWords,
  onOpenDueReview,
  onOpenGrammarLesson,
}) {
  const [activeTab, setActiveTab] = useState('school'); // 'school' | 'languages'
  const [decks, setDecks] = useState([]);
  const [pastResults, setPastResults] = useState([]);
  const [loading, setLoading] = useState(() => Boolean(student?.class_id));
  const [lockedModal, setLockedModal] = useState(null);

useEffect(() => {
    let active = true;
    const loadDecks = async () => {
      if (!student || !student.class_id) {
        if (active) setLoading(false);
        return;
      }

      const studentIdentifier = student.name || student.username || (student.id ? String(student.id) : '');

      try {
        const [decksRes, resultsRes] = await Promise.all([
          axiosClient.get(`/exams/classes/${student.class_id}/decks?student_id=${student.id || ''}`),
          studentIdentifier
            ? axiosClient.get(`/exams/history/${encodeURIComponent(studentIdentifier)}`).catch(() => ({ data: [] }))
            : Promise.resolve({ data: [] }),
        ]);
        if (!active) return;
        setDecks(Array.isArray(decksRes.data) ? decksRes.data : []);
        setPastResults(Array.isArray(resultsRes.data) ? resultsRes.data : []);
      } catch (err) {
        console.error('Failed to load student curriculum decks:', err);
        if (active) setDecks([]);
      } finally {
        if (active) setLoading(false);
      }
    };
    loadDecks();
    return () => {
      active = false;
    };
  }, [student]);

  return (
    <div style={{ maxWidth: '1000px', margin: '0 auto', padding: '2.5rem 1.5rem' }}>
      {/* Student Welcome Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>
            Welcome back, {student?.name || 'Student'}!
          </h2>
          <p style={{ margin: '4px 0 0 0', color: 'var(--color-text-secondary)' }}>
            Enrolled in: <strong>{student?.classGrade || 'Class 10'}</strong>
          </p>
        </div>

        {/* Mode Switcher: School Subjects vs Language Studio */}
        <div
          style={{
            display: 'inline-flex',
            background: 'var(--bg-muted)',
            padding: '5px',
            borderRadius: '14px',
            border: '1px solid var(--border-color)',
            gap: '6px',
          }}
        >
          <button
            type="button"
            onClick={() => setActiveTab('school')}
            style={{
              padding: '9px 18px',
              borderRadius: '10px',
              border: 'none',
              fontWeight: 700,
              fontSize: '0.9rem',
              cursor: 'pointer',
              background: activeTab === 'school' ? 'var(--bg-card)' : 'transparent',
              color: activeTab === 'school' ? 'var(--color-primary)' : 'var(--color-text-secondary)',
              boxShadow: activeTab === 'school' ? '0 2px 8px rgba(0,0,0,0.06)' : 'none',
            }}
          >
            📚 School Subjects
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('languages')}
            style={{
              padding: '9px 18px',
              borderRadius: '10px',
              border: 'none',
              fontWeight: 700,
              fontSize: '0.9rem',
              cursor: 'pointer',
              background: activeTab === 'languages' ? 'var(--bg-card)' : 'transparent',
              color: activeTab === 'languages' ? 'var(--color-primary)' : 'var(--color-text-secondary)',
              boxShadow: activeTab === 'languages' ? '0 2px 8px rgba(0,0,0,0.06)' : 'none',
            }}
          >
            🌍 Language Studio
          </button>
        </div>
      </div>

      {activeTab === 'languages' ? (
        <div style={{ marginBottom: '2.5rem' }}>
          <LanguageStudio
            student={student}
            onLearnWords={onLearnWords}
            onOpenDueReview={onOpenDueReview}
            onOpenGrammarLesson={onOpenGrammarLesson}
            onStartQuiz={onStartPractice}
          />
        </div>
      ) : (
        <>
          {/* Available Decks Grid */}
          <h3 style={{ fontSize: '1.25rem', marginBottom: '1.25rem', color: 'var(--color-text-dark)' }}>
            Your Practice Decks ({student?.classGrade || 'Class 10'})
          </h3>

      {loading ? (
        <div style={{
          background: 'var(--bg-card)',
          borderRadius: 'var(--card-radius)',
          border: '1px solid var(--border-color)',
          padding: '3rem',
          textAlign: 'center'
        }}>
          <p style={{ color: 'var(--color-text-secondary)', margin: 0 }}>Loading your practice decks...</p>
        </div>
      ) : decks.length === 0 ? (
        <div style={{
          background: 'var(--bg-card)',
          borderRadius: 'var(--card-radius)',
          border: '1px solid var(--border-color)',
          padding: '3rem',
          textAlign: 'center'
        }}>
          <p style={{ color: 'var(--color-text-secondary)', margin: 0 }}>
            No practice decks are published for {student?.classGrade || 'Class 10'} yet.
          </p>
        </div>
      ) : (
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
          gap: '1.5rem',
          marginBottom: '2.5rem'
        }}>
          {decks.map((deck) => (
            <div
              key={deck.chapter_id}
              style={{
                background: 'var(--bg-card)',
                borderRadius: 'var(--card-radius)',
                border: '1px solid var(--border-color)',
                boxShadow: 'var(--card-shadow)',
                padding: '1.75rem',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between'
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                  <span style={{
                    fontSize: '0.75rem',
                    fontWeight: 700,
                    color: 'var(--color-primary)',
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em'
                  }}>
                    {deck.subject_name}
                  </span>
                  {deck.is_locked ? (
                    <span style={{
                      background: '#FEF2F2',
                      color: '#DC2626',
                      border: '1px solid #FECACA',
                      fontSize: '0.7rem',
                      fontWeight: 700,
                      padding: '2px 8px',
                      borderRadius: '12px',
                    }}>
                      🔒 Locked
                    </span>
                  ) : deck.is_sample ? (
                    <span style={{
                      background: '#ECFDF5',
                      color: '#059669',
                      border: '1px solid #A7F3D0',
                      fontSize: '0.7rem',
                      fontWeight: 700,
                      padding: '2px 8px',
                      borderRadius: '12px',
                    }}>
                      ✨ Free Sample
                    </span>
                  ) : null}
                </div>
                <h4 style={{ margin: '8px 0 6px 0', fontSize: '1.2rem', color: 'var(--color-text-dark)' }}>
                  {deck.chapter_name}
                </h4>
                <p style={{ margin: '0 0 1.25rem 0', color: 'var(--color-text-muted)', fontSize: '0.85rem' }}>
                  {deck.question_count ?? 0} Questions Available
                </p>
              </div>

              {deck.is_locked ? (
                <button
                  type="button"
                  onClick={() => setLockedModal(deck)}
                  style={{
                    width: '100%',
                    padding: '11px',
                    background: '#F3F4F6',
                    color: '#6B7280',
                    border: '1px solid #D1D5DB',
                    borderRadius: 'var(--button-radius)',
                    fontWeight: 700,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '6px'
                  }}
                >
                  <span>🔒</span> Ask Parent to Unlock
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => onStartPractice({ id: deck.chapter_id, name: deck.chapter_name })}
                  style={{
                    width: '100%',
                    padding: '11px',
                    background: 'var(--color-primary)',
                    color: '#fff',
                    border: 'none',
                    borderRadius: 'var(--button-radius)',
                    fontWeight: 700,
                    cursor: 'pointer'
                  }}
                >
                  Start Practice →
                </button>
              )}
            </div>
          ))}
        </div>
      )}
        </>
      )}

      {/* Historical Performance List */}
      <h3 style={{ fontSize: '1.25rem', marginBottom: '1rem', color: 'var(--color-text-dark)' }}>Recent Scores</h3>
      <div style={{
        background: 'var(--bg-card)',
        borderRadius: 'var(--card-radius)',
        border: '1px solid var(--border-color)',
        boxShadow: 'var(--card-shadow)',
        overflow: 'hidden'
      }}>
        {pastResults.length === 0 ? (
          <p style={{ padding: '2rem', textAlign: 'center', color: 'var(--color-text-muted)', margin: 0 }}>
            No practice sessions completed yet. Choose a deck above to start!
          </p>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: 'var(--bg-muted)', borderBottom: '1px solid var(--border-color)', fontSize: '0.85rem' }}>
                <th style={{ padding: '14px 18px' }}>Chapter</th>
                <th style={{ padding: '14px 18px' }}>Score</th>
                <th style={{ padding: '14px 18px' }}>Percentage</th>
              </tr>
            </thead>
            <tbody>
              {pastResults.map((r) => (
                <tr key={r.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                  <td style={{ padding: '14px 18px', fontWeight: 600 }}>{r.chapter_name}</td>
                  <td style={{ padding: '14px 18px' }}>{r.score} / {r.total_questions}</td>
                  <td style={{ padding: '14px 18px', fontWeight: 700, color: r.percentage >= 70 ? '#16a34a' : '#ea580c' }}>
                    {r.percentage.toFixed(0)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {/* Soft Paywall Informational Modal */}
      {lockedModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(0, 0, 0, 0.5)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 9999,
          padding: '1rem',
        }}>
          <div style={{
            background: '#fff',
            borderRadius: '24px',
            padding: '2.5rem',
            maxWidth: '480px',
            width: '100%',
            textAlign: 'center',
            boxShadow: '0 20px 40px rgba(0,0,0,0.2)',
          }}>
            <span style={{ fontSize: '3rem', display: 'block', marginBottom: '1rem' }}>🔒</span>
            <h3 style={{ margin: '0 0 8px 0', fontSize: '1.4rem', color: '#1F2937' }}>
              Chapter Locked
            </h3>
            <p style={{ fontWeight: 600, color: 'var(--color-primary)', margin: '0 0 1rem 0' }}>
              {lockedModal.chapter_name} ({lockedModal.subject_name})
            </p>
            <p style={{ color: '#4B5563', fontSize: '0.95rem', lineHeight: '1.5', margin: '0 0 2rem 0' }}>
              This practice deck requires an active family plan. Ask your parent to renew the subscription from their Family Hub to unlock all chapters!
            </p>
            <button
              type="button"
              onClick={() => setLockedModal(null)}
              style={{
                width: '100%',
                padding: '12px',
                background: 'var(--color-primary)',
                color: '#fff',
                border: 'none',
                borderRadius: '14px',
                fontWeight: 700,
                fontSize: '1rem',
                cursor: 'pointer',
              }}
            >
              Got It, Keep Practicing Free Samples
            </button>
          </div>
        </div>
      )}
    </div>
  );
}