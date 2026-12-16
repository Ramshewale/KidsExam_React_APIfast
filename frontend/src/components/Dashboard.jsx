import { useState, useEffect } from 'react';
import { ArrowRight, BookOpen, Globe, Lock, Search, Sparkles } from 'lucide-react';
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
  const [searchQuery, setSearchQuery] = useState('');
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

  const filteredDecks = decks.filter((d) => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return d.chapter_name.toLowerCase().includes(q) || d.subject_name.toLowerCase().includes(q);
  });

  return (
    <div style={{ maxWidth: '1040px', margin: '0 auto', padding: '2rem 1.25rem 3.5rem' }}>
      {/* Student Welcome Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.75rem', flexWrap: 'wrap', gap: '14px' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.85rem', fontWeight: 900, color: 'var(--color-text-dark)' }}>
            Welcome back, {student?.name || 'Student'}!
          </h2>
          <p style={{ margin: '4px 0 0 0', color: 'var(--color-text-secondary)', fontWeight: 600 }}>
            Enrolled in: <strong style={{ color: 'var(--color-primary)' }}>{student?.classGrade || 'Class 10'}</strong>
          </p>
        </div>

        {/* Mode Switcher: School Subjects vs Language Studio */}
        <div
          style={{
            display: 'inline-flex',
            background: 'var(--bg-muted)',
            padding: '6px',
            borderRadius: '18px',
            border: '2px solid var(--border-color)',
            gap: '6px',
          }}
        >
          <button
            type="button"
            onClick={() => setActiveTab('school')}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '7px',
              padding: '10px 18px',
              borderRadius: '13px',
              border: 'none',
              fontWeight: 800,
              fontSize: '0.9rem',
              cursor: 'pointer',
              background: activeTab === 'school' ? '#FFFFFF' : 'transparent',
              color: activeTab === 'school' ? 'var(--color-primary)' : 'var(--color-text-secondary)',
              boxShadow: activeTab === 'school' ? '0 2px 8px rgba(0,0,0,0.08)' : 'none',
            }}
          >
            <BookOpen size={17} /> School Subjects
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('languages')}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '7px',
              padding: '10px 18px',
              borderRadius: '13px',
              border: 'none',
              fontWeight: 800,
              fontSize: '0.9rem',
              cursor: 'pointer',
              background: activeTab === 'languages' ? '#FFFFFF' : 'transparent',
              color: activeTab === 'languages' ? 'var(--color-primary)' : 'var(--color-text-secondary)',
              boxShadow: activeTab === 'languages' ? '0 2px 8px rgba(0,0,0,0.08)' : 'none',
            }}
          >
            <Globe size={17} /> Language Studio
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
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', flexWrap: 'wrap', gap: '12px' }}>
            <h3 style={{ fontSize: '1.25rem', margin: 0, fontWeight: 800, color: 'var(--color-text-dark)' }}>
              Your Practice Decks ({student?.classGrade || 'Class 10'})
            </h3>

            {decks.length > 4 && (
              <div style={{ position: 'relative', minWidth: '240px' }}>
                <Search size={16} color="#94A3B8" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search chapters..."
                  style={{
                    width: '100%',
                    padding: '9px 12px 9px 36px',
                    borderRadius: '12px',
                    border: '2px solid var(--border-color)',
                    background: '#fff',
                    fontSize: '0.88rem',
                    fontWeight: 600,
                  }}
                />
              </div>
            )}
          </div>

          {loading ? (
            <div className="card-tactile" style={{ padding: '3rem', textAlign: 'center' }}>
              <p style={{ color: 'var(--color-text-secondary)', margin: 0, fontWeight: 700 }}>Loading your practice decks...</p>
            </div>
          ) : filteredDecks.length === 0 ? (
            <div className="card-tactile" style={{ padding: '3rem', textAlign: 'center' }}>
              <p style={{ color: 'var(--color-text-secondary)', margin: 0, fontWeight: 700 }}>
                {decks.length === 0
                  ? `No practice decks are published for ${student?.classGrade || 'Class 10'} yet.`
                  : 'No chapters matched your search.'}
              </p>
            </div>
          ) : (
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
              gap: '1.25rem',
              marginBottom: '2.5rem'
            }}>
              {filteredDecks.map((deck) => (
                <div
                  key={deck.chapter_id}
                  className="card-tactile"
                  style={{
                    padding: '1.5rem',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between'
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                      <span style={{
                        fontSize: '0.75rem',
                        fontWeight: 800,
                        color: 'var(--color-primary)',
                        textTransform: 'uppercase',
                        letterSpacing: '0.05em'
                      }}>
                        {deck.subject_name}
                      </span>
                      {deck.is_locked ? (
                        <span style={{
                          display: 'inline-flex', alignItems: 'center', gap: '4px',
                          background: '#FEF2F2', color: '#DC2626', border: '1px solid #FECACA',
                          fontSize: '0.72rem', fontWeight: 800, padding: '3px 9px', borderRadius: '999px',
                        }}>
                          <Lock size={12} /> Locked
                        </span>
                      ) : deck.is_sample ? (
                        <span style={{
                          display: 'inline-flex', alignItems: 'center', gap: '4px',
                          background: '#ECFDF5', color: '#059669', border: '1px solid #A7F3D0',
                          fontSize: '0.72rem', fontWeight: 800, padding: '3px 9px', borderRadius: '999px',
                        }}>
                          <Sparkles size={12} /> Free Sample
                        </span>
                      ) : null}
                    </div>
                    <h4 style={{ margin: '6px 0 6px 0', fontSize: '1.18rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>
                      {deck.chapter_name}
                    </h4>
                    <p style={{ margin: '0 0 1.25rem 0', color: 'var(--color-text-secondary)', fontSize: '0.86rem', fontWeight: 600 }}>
                      {deck.question_count ?? 0} Questions Available
                    </p>
                  </div>

                  {deck.is_locked ? (
                    <button
                      type="button"
                      onClick={() => setLockedModal(deck)}
                      className="btn-tactile btn-secondary"
                      style={{ width: '100%', padding: '11px', background: '#F8FAFC', color: '#64748B', fontSize: '0.9rem' }}
                    >
                      <Lock size={15} /> Ask Parent to Unlock
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => onStartPractice({ id: deck.chapter_id, name: deck.chapter_name })}
                      className="btn-tactile btn-primary"
                      style={{ width: '100%', padding: '11px', fontSize: '0.94rem' }}
                    >
                      Start Practice <ArrowRight size={16} />
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* Historical Performance List */}
      <h3 style={{ fontSize: '1.25rem', marginBottom: '1rem', fontWeight: 800, color: 'var(--color-text-dark)' }}>Recent Scores</h3>
      <div className="card-tactile table-scroll" style={{ overflow: 'hidden' }}>
        {pastResults.length === 0 ? (
          <p style={{ padding: '2rem', textAlign: 'center', color: 'var(--color-text-muted)', margin: 0, fontWeight: 600 }}>
            No practice sessions completed yet. Choose a deck above to start!
          </p>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: '#F8FAFC', borderBottom: '2px solid var(--border-color)', fontSize: '0.84rem', color: 'var(--color-text-secondary)' }}>
                <th style={{ padding: '14px 18px' }}>Chapter</th>
                <th style={{ padding: '14px 18px' }}>Score</th>
                <th style={{ padding: '14px 18px' }}>Percentage</th>
              </tr>
            </thead>
            <tbody>
              {pastResults.map((r) => (
                <tr key={r.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                  <td style={{ padding: '14px 18px', fontWeight: 700 }}>{r.chapter_name}</td>
                  <td style={{ padding: '14px 18px', fontWeight: 600 }}>{r.score} / {r.total_questions}</td>
                  <td style={{ padding: '14px 18px', fontWeight: 800, color: r.percentage >= 70 ? 'var(--color-success)' : 'var(--color-warning)' }}>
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
          position: 'fixed', inset: 0, backgroundColor: 'rgba(15, 23, 42, 0.55)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '1rem',
        }}>
          <div className="card-tactile" style={{ padding: '2.25rem', maxWidth: '460px', width: '100%', textAlign: 'center', animation: 'popIn 0.2s ease' }}>
            <div style={{ width: '60px', height: '60px', borderRadius: '18px', background: '#FEF2F2', border: '2px solid #FECACA', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1rem' }}>
              <Lock size={28} color="#DC2626" />
            </div>
            <h3 style={{ margin: '0 0 8px 0', fontSize: '1.35rem', fontWeight: 900 }}>Chapter Locked</h3>
            <p style={{ fontWeight: 800, color: 'var(--color-primary)', margin: '0 0 10px 0' }}>
              {lockedModal.chapter_name} ({lockedModal.subject_name})
            </p>
            <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.94rem', lineHeight: '1.5', margin: '0 0 1.75rem 0' }}>
              This practice deck requires an active family plan. Ask your parent to renew the subscription from their Family Hub to unlock all chapters!
            </p>
            <button
              type="button"
              onClick={() => setLockedModal(null)}
              className="btn-tactile btn-primary"
              style={{ width: '100%', padding: '12px', fontSize: '1rem' }}
            >
              Got It, Keep Practicing Free Samples
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
