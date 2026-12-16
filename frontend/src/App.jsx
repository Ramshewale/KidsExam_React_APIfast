import { useState } from 'react';
import { ArrowLeft, Flame, LogOut } from 'lucide-react';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import ParentDashboard from './components/ParentDashboard';
import TestSession from './components/TestSession';
import ResultView from './components/ResultView';
import AdminPortal from './components/AdminPortal';
import LanguageLearnView from './components/LanguageLearnView';
import GrammarLessonView from './components/GrammarLessonView';

export default function App() {
  const [currentUser, setCurrentUser] = useState(null);
  const [activeStudent, setActiveStudent] = useState(null);
  const [view, setView] = useState('login'); // 'login' | 'parent' | 'student_dash' | 'test' | 'result' | 'admin' | 'lang_learn' | 'due_review' | 'grammar_lesson'
  const [selectedChapter, setSelectedChapter] = useState(null);
  const [customQuestions, setCustomQuestions] = useState(null);
  const [isMistakesMode, setIsMistakesMode] = useState(false);
  const [reviewLangCode, setReviewLangCode] = useState(null);
  const [testResult, setTestResult] = useState(null);

  const handleAuthSuccess = (authData) => {
    setCurrentUser(authData);
    if (authData.role === 'Admin') {
      setView('admin');
    } else if (authData.role === 'Parent') {
      setView('parent');
    } else if (authData.role === 'Student') {
      setActiveStudent({
        id: authData.user_id,
        name: authData.name,
        class_id: authData.class_id,
        classGrade: authData.class_name || 'Class 10',
        streak_days: authData.streak_days || 0,
      });
      setView('student_dash');
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('auth_token');
    setCurrentUser(null);
    setActiveStudent(null);
    setSelectedChapter(null);
    setCustomQuestions(null);
    setIsMistakesMode(false);
    setTestResult(null);
    setView('login');
  };

  const handleParentSelectStudent = (child) => {
    setActiveStudent({
      id: child.id,
      name: child.name,
      class_id: child.class_id,
      classGrade: child.class_name || 'Class 10',
      streak_days: child.streak_days || 0,
    });
    setView('student_dash');
  };

  const handleStartPractice = (chapter) => {
    setSelectedChapter(chapter);
    setCustomQuestions(null);
    setIsMistakesMode(false);
    setView('test');
  };

  const handlePracticeMistakes = (questions, chapter) => {
    setSelectedChapter(chapter);
    setCustomQuestions(questions);
    setIsMistakesMode(true);
    setView('test');
  };

  const handleLearnWords = (chapter) => {
    setSelectedChapter(chapter);
    setView('lang_learn');
  };

  const handleOpenDueReview = (langCode) => {
    setReviewLangCode(langCode);
    setView('due_review');
  };

  const handleOpenGrammarLesson = (chapter) => {
    setSelectedChapter(chapter);
    setView('grammar_lesson');
  };

  const handleCompleteTest = (resultData) => {
    setTestResult(resultData);
    setView('result');
  };

  return (
    <div style={{ minHeight: '100vh', backgroundColor: 'var(--bg-page)' }}>
      {/* Tactile Branded Top Ribbon */}
      {currentUser && (
        <header
          style={{
            background: '#FFFFFF',
            borderBottom: '2px solid var(--border-color)',
            padding: '12px 24px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: '12px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div
              style={{
                width: '38px',
                height: '38px',
                borderRadius: '12px',
                background: 'var(--color-primary)',
                borderBottom: '3px solid var(--color-primary-shadow)',
                color: '#fff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 900,
                fontSize: '1.1rem',
              }}
            >
              R
            </div>
            <div>
              <div style={{ fontWeight: 900, color: 'var(--color-text-dark)', fontSize: '1rem', lineHeight: 1.15 }}>
                I'm Ready For Exam
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--color-text-secondary)', fontWeight: 700 }}>
                {currentUser.name} • {currentUser.role}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
            {activeStudent?.streak_days > 0 && currentUser.role === 'Student' && (
              <span
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '5px',
                  padding: '6px 12px',
                  borderRadius: '999px',
                  background: '#FEF3C7',
                  border: '1.5px solid #FDE68A',
                  color: '#B45309',
                  fontSize: '0.8rem',
                  fontWeight: 800,
                }}
              >
                <Flame size={15} /> {activeStudent.streak_days}-Day Streak
              </span>
            )}

            {currentUser.role === 'Parent' && view === 'student_dash' && (
              <button
                type="button"
                onClick={() => setView('parent')}
                className="btn-tactile btn-secondary"
                style={{ padding: '7px 14px', fontSize: '0.84rem' }}
              >
                <ArrowLeft size={15} /> Back to Family Hub
              </button>
            )}

            <button
              type="button"
              onClick={handleLogout}
              className="btn-tactile btn-danger"
              style={{ padding: '7px 14px', fontSize: '0.84rem' }}
            >
              <LogOut size={15} /> Sign Out
            </button>
          </div>
        </header>
      )}

      {/* Main Routed Views */}
      {view === 'login' && <Login onAuthSuccess={handleAuthSuccess} />}

      {view === 'parent' && (
        <ParentDashboard
          parentUser={currentUser}
          onSelectStudent={handleParentSelectStudent}
          onLogout={handleLogout}
        />
      )}

      {view === 'student_dash' && (
        <Dashboard
          student={activeStudent}
          onStartPractice={handleStartPractice}
          onLearnWords={handleLearnWords}
          onOpenDueReview={handleOpenDueReview}
          onOpenGrammarLesson={handleOpenGrammarLesson}
        />
      )}

      {view === 'lang_learn' && (
        <LanguageLearnView
          student={activeStudent}
          chapter={selectedChapter}
          onBack={() => setView('student_dash')}
          onStartQuiz={handleStartPractice}
        />
      )}

      {view === 'due_review' && (
        <LanguageLearnView
          student={activeStudent}
          dueMode={true}
          languageCode={reviewLangCode}
          onBack={() => setView('student_dash')}
        />
      )}

      {view === 'grammar_lesson' && (
        <GrammarLessonView
          student={activeStudent}
          chapter={selectedChapter}
          onBack={() => setView('student_dash')}
          onStartPractice={handleStartPractice}
        />
      )}

      {view === 'test' && (
        <TestSession
          key={`${selectedChapter?.id || 'c'}-${isMistakesMode ? 'm' : 'n'}-${customQuestions?.length || 0}`}
          student={activeStudent}
          chapter={selectedChapter}
          customQuestions={customQuestions}
          isMistakesMode={isMistakesMode}
          onCompleteTest={handleCompleteTest}
          onExit={() => setView('student_dash')}
        />
      )}

      {view === 'result' && (
        <ResultView
          result={testResult}
          student={activeStudent}
          chapter={selectedChapter}
          isMistakesMode={isMistakesMode}
          onPracticeAgain={() => setView('student_dash')}
          onPracticeMistakes={handlePracticeMistakes}
        />
      )}

      {view === 'admin' && <AdminPortal />}
    </div>
  );
}
