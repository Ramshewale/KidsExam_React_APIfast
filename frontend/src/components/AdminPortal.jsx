import { useState } from 'react';
import { CreditCard, FileText, FolderTree, Globe, Users } from 'lucide-react';
import AdminQuestionBank from './AdminQuestionBank';
import CurriculumManager from './CurriculumManager';
import AdminUsersManager from './AdminUsersManager';
import AdminLanguageManager from './AdminLanguageManager';

export default function AdminPortal() {
  const [activeTab, setActiveTab] = useState('questions'); // 'questions' | 'curriculum' | 'languages' | 'users' | 'billing'

  const tabStyle = (tabId) => ({
    display: 'inline-flex',
    alignItems: 'center',
    gap: '7px',
    padding: '10px 18px',
    borderRadius: '13px',
    border: 'none',
    cursor: 'pointer',
    fontWeight: 800,
    fontSize: '0.88rem',
    whiteSpace: 'nowrap',
    transition: 'all 0.15s ease',
    background: activeTab === tabId ? '#FFFFFF' : 'transparent',
    color: activeTab === tabId ? 'var(--color-primary)' : 'var(--color-text-secondary)',
    boxShadow: activeTab === tabId ? '0 2px 8px rgba(0,0,0,0.08)' : 'none',
  });

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '1.5rem 1.25rem 3.5rem' }}>
      {/* Tactile Admin Navigation Bar */}
      <div
        className="table-scroll"
        style={{
          display: 'flex',
          alignItems: 'center',
          background: 'var(--bg-muted)',
          padding: '6px',
          borderRadius: '18px',
          marginBottom: '1.5rem',
          border: '2px solid var(--border-color)',
          gap: '6px',
        }}
      >
        <button type="button" style={tabStyle('questions')} onClick={() => setActiveTab('questions')}>
          <FileText size={16} /> Question Bank
        </button>
        <button type="button" style={tabStyle('curriculum')} onClick={() => setActiveTab('curriculum')}>
          <FolderTree size={16} /> Curriculum Management
        </button>
        <button type="button" style={tabStyle('languages')} onClick={() => setActiveTab('languages')}>
          <Globe size={16} /> Language Studio
        </button>
        <button type="button" style={tabStyle('users')} onClick={() => setActiveTab('users')}>
          <Users size={16} /> Parents &amp; Students
        </button>
        <button type="button" style={tabStyle('billing')} onClick={() => setActiveTab('billing')}>
          <CreditCard size={16} /> Payments &amp; Access
        </button>
      </div>

      {/* Render Active Module */}
      {activeTab === 'questions' && <AdminQuestionBank />}
      {activeTab === 'curriculum' && <CurriculumManager />}
      {activeTab === 'languages' && <AdminLanguageManager />}
      {activeTab === 'users' && <AdminUsersManager />}
      {activeTab === 'billing' && (
        <div className="card-tactile" style={{ padding: '3rem', textAlign: 'center' }}>
          <CreditCard size={40} color="#4F46E5" style={{ marginBottom: '0.75rem' }} />
          <h3 style={{ margin: '0 0 0.5rem 0', color: 'var(--color-text-dark)', fontWeight: 900 }}>
            Payment &amp; Subscription Gateway
          </h3>
          <p style={{ color: 'var(--color-text-secondary)', margin: 0, fontWeight: 600 }}>
            Payment reconciliation and licensing tiers will be managed here.
          </p>
        </div>
      )}
    </div>
  );
}
