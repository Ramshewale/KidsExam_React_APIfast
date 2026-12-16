import { useState, useEffect, useRef, useCallback } from 'react';
import axiosClient from '../api/axiosClient';

export default function AdminLanguageManager() {
  const [catalog, setCatalog] = useState([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState('');
  const [selectedChapterId, setSelectedChapterId] = useState('');
  const [words, setWords] = useState([]);
  const [lessonJsonText, setLessonJsonText] = useState('');
  const [loading, setLoading] = useState(true);
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [seeding, setSeeding] = useState(false);

  // New word form
  const [newWord, setNewWord] = useState({
    word: '',
    transliteration: '',
    meaning_en: '',
    part_of_speech: 'noun',
    gender_or_article: '',
    example_sentence: '',
    example_translation: '',
  });
  const fileInputRef = useRef(null);

  const fetchCatalog = useCallback(async () => {
    try {
      const res = await axiosClient.get('/languages/catalog');
      const list = Array.isArray(res.data) ? res.data : [];
      setCatalog(list);
      if (list.length > 0) {
        setSelectedSubjectId((prev) => prev || String(list[0].subject_id));
        if (list[0].units?.length > 0) {
          setSelectedChapterId((prev) => prev || String(list[0].units[0].chapter_id));
        }
      }
    } catch {
      setErrorMsg('Failed to load Language Studio catalog.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    const init = async () => {
      try {
        const res = await axiosClient.get('/languages/catalog');
        if (!active) return;
        const list = Array.isArray(res.data) ? res.data : [];
        setCatalog(list);
        if (list.length > 0) {
          setSelectedSubjectId((prev) => prev || String(list[0].subject_id));
          if (list[0].units?.length > 0) {
            setSelectedChapterId((prev) => prev || String(list[0].units[0].chapter_id));
          }
        }
      } catch {
        if (active) setErrorMsg('Failed to load Language Studio catalog.');
      } finally {
        if (active) setLoading(false);
      }
    };
    init();
    return () => {
      active = false;
    };
  }, []);

  const activeSubject = catalog.find((s) => String(s.subject_id) === String(selectedSubjectId));
  const activeUnit = activeSubject?.units?.find((u) => String(u.chapter_id) === String(selectedChapterId));

  useEffect(() => {
    let active = true;
    const loadUnitData = async () => {
      if (!selectedChapterId) {
        if (active) {
          setWords([]);
          setLessonJsonText('');
        }
        return;
      }
      try {
        const [wordsRes, learnRes] = await Promise.all([
          axiosClient.get(`/admin/languages/chapters/${selectedChapterId}/words`),
          axiosClient.get(`/languages/chapters/${selectedChapterId}/learn`),
        ]);
        if (!active) return;
        setWords(Array.isArray(wordsRes.data) ? wordsRes.data : []);
        setLessonJsonText(
          learnRes.data?.lesson_content ? JSON.stringify(learnRes.data.lesson_content, null, 2) : ''
        );
      } catch {
        if (active) {
          setWords([]);
          setLessonJsonText('');
        }
      }
    };
    loadUnitData();
    return () => {
      active = false;
    };
  }, [selectedChapterId]);

  const handleSeedStarter = async () => {
    setSeeding(true);
    setErrorMsg('');
    setStatusMsg('');
    try {
      const res = await axiosClient.post('/admin/languages/seed-starter');
      setStatusMsg(res.data?.message || 'Starter languages seeded!');
      await fetchCatalog();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to seed starter languages.');
    } finally {
      setSeeding(false);
    }
  };

  const handleAddWord = async (e) => {
    e.preventDefault();
    if (!selectedChapterId) return;
    setErrorMsg('');
    setStatusMsg('');
    try {
      await axiosClient.post('/admin/languages/words', {
        chapter_id: Number(selectedChapterId),
        ...newWord,
        audio_lang: activeSubject?.speech_lang || 'en-US',
      });
      setNewWord({
        word: '',
        transliteration: '',
        meaning_en: '',
        part_of_speech: 'noun',
        gender_or_article: '',
        example_sentence: '',
        example_translation: '',
      });
      setStatusMsg('Vocabulary word added!');
      const res = await axiosClient.get(`/admin/languages/chapters/${selectedChapterId}/words`);
      setWords(res.data || []);
      fetchCatalog();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to add word.');
    }
  };

  const handleDeleteWord = async (wordId) => {
    try {
      await axiosClient.delete(`/admin/languages/words/${wordId}`);
      setWords((prev) => prev.filter((w) => w.id !== wordId));
      setStatusMsg('Word deleted.');
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to delete word.');
    }
  };

  const handleBulkUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !selectedChapterId) return;
    setErrorMsg('');
    setStatusMsg('');
    const fd = new FormData();
    fd.append('file', file);
    try {
      const res = await axiosClient.post(
        `/admin/languages/chapters/${selectedChapterId}/words/bulk-upload`,
        fd,
        { headers: { 'Content-Type': 'multipart/form-data' } }
      );
      setStatusMsg(`Imported ${res.data.created_count} words (skipped ${res.data.skipped_count} duplicates).`);
      const wordsRes = await axiosClient.get(`/admin/languages/chapters/${selectedChapterId}/words`);
      setWords(wordsRes.data || []);
      fetchCatalog();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Bulk word import failed.');
    } finally {
      e.target.value = '';
    }
  };

  const handleSaveLesson = async () => {
    if (!selectedChapterId) return;
    setErrorMsg('');
    setStatusMsg('');
    try {
      const parsed = JSON.parse(lessonJsonText || '{}');
      await axiosClient.put(`/admin/languages/chapters/${selectedChapterId}/lesson`, {
        lesson_content: parsed,
      });
      setStatusMsg('Grammar lesson saved!');
      fetchCatalog();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Invalid JSON or failed to save lesson.');
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.65rem', fontWeight: 800 }}>🌍 Language Studio Content Manager</h2>
          <p style={{ margin: '4px 0 0 0', color: 'var(--color-text-secondary)' }}>
            Manage vocabulary flashcards, transliterations, and grammar mini-lessons for English, German, Hindi & Marathi.
          </p>
        </div>
        <button
          type="button"
          disabled={seeding}
          onClick={handleSeedStarter}
          style={{
            padding: '10px 16px',
            background: '#059669',
            color: '#fff',
            border: 'none',
            borderRadius: '10px',
            fontWeight: 700,
            cursor: seeding ? 'not-allowed' : 'pointer',
          }}
        >
          {seeding ? 'Seeding...' : '🌱 Seed 4-Language Starter Pack'}
        </button>
      </div>

      {statusMsg && (
        <div style={{ padding: '12px 16px', background: '#dcfce7', color: '#166534', borderRadius: '10px', marginBottom: '1rem', fontWeight: 600 }}>
          {statusMsg}
        </div>
      )}
      {errorMsg && (
        <div style={{ padding: '12px 16px', background: '#fee2e2', color: '#991b1b', borderRadius: '10px', marginBottom: '1rem', fontWeight: 600 }}>
          {errorMsg}
        </div>
      )}

      {/* Selector Bar */}
      <div style={{ background: 'var(--bg-card)', padding: '1.25rem', borderRadius: '16px', border: '1px solid var(--border-color)', marginBottom: '1.5rem', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '12px' }}>
        <div>
          <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 700, color: '#64748b', marginBottom: '4px' }}>LANGUAGE TRACK</label>
          <select
            value={selectedSubjectId}
            onChange={(e) => {
              const sid = e.target.value;
              setSelectedSubjectId(sid);
              const subj = catalog.find((s) => String(s.subject_id) === sid);
              setSelectedChapterId(subj?.units?.[0]?.chapter_id ? String(subj.units[0].chapter_id) : '');
            }}
            style={{ width: '100%', padding: '9px 12px', borderRadius: '8px', border: '1px solid #cbd5e1' }}
          >
            {catalog.map((s) => (
              <option key={s.subject_id} value={s.subject_id}>
                {s.flag} {s.language_name} ({s.proficiency_level})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 700, color: '#64748b', marginBottom: '4px' }}>UNIT / CHAPTER</label>
          <select
            value={selectedChapterId}
            onChange={(e) => setSelectedChapterId(e.target.value)}
            style={{ width: '100%', padding: '9px 12px', borderRadius: '8px', border: '1px solid #cbd5e1' }}
          >
            {(activeSubject?.units || []).map((u) => (
              <option key={u.chapter_id} value={u.chapter_id}>
                [{u.unit_type}] {u.chapter_name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <p style={{ color: 'var(--color-text-secondary)' }}>Loading language units...</p>
      ) : !activeUnit ? (
        <div style={{ background: 'var(--bg-card)', padding: '2rem', borderRadius: '16px', textAlign: 'center' }}>
          Select a language unit above to inspect or add content.
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1.5rem' }}>
          {/* Left: Vocabulary Words Panel */}
          <div style={{ background: 'var(--bg-card)', borderRadius: '18px', border: '1px solid var(--border-color)', padding: '1.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap', gap: '8px' }}>
              <h3 style={{ margin: 0, fontSize: '1.15rem' }}>📖 Vocabulary Words ({words.length})</h3>
              <div>
                <input ref={fileInputRef} type="file" accept=".json,.csv" style={{ display: 'none' }} onChange={handleBulkUpload} />
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  style={{ padding: '7px 12px', background: '#0F172A', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: 600, fontSize: '0.82rem', cursor: 'pointer' }}
                >
                  ⤒ Bulk Import Words
                </button>
              </div>
            </div>

            <form onSubmit={handleAddWord} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '1.25rem', padding: '12px', background: '#F8FAFC', borderRadius: '12px' }}>
              <input required placeholder="Word (e.g. der Apfel / पानी)" value={newWord.word} onChange={(e) => setNewWord({ ...newWord, word: e.target.value })} style={{ padding: '8px', borderRadius: '6px', border: '1px solid #cbd5e1' }} />
              <input placeholder="Transliteration (e.g. paani)" value={newWord.transliteration} onChange={(e) => setNewWord({ ...newWord, transliteration: e.target.value })} style={{ padding: '8px', borderRadius: '6px', border: '1px solid #cbd5e1' }} />
              <input required placeholder="English Meaning" value={newWord.meaning_en} onChange={(e) => setNewWord({ ...newWord, meaning_en: e.target.value })} style={{ padding: '8px', borderRadius: '6px', border: '1px solid #cbd5e1' }} />
              <input placeholder="Article / Gender (der/die/das)" value={newWord.gender_or_article} onChange={(e) => setNewWord({ ...newWord, gender_or_article: e.target.value })} style={{ padding: '8px', borderRadius: '6px', border: '1px solid #cbd5e1' }} />
              <input placeholder="Example sentence" value={newWord.example_sentence} onChange={(e) => setNewWord({ ...newWord, example_sentence: e.target.value })} style={{ padding: '8px', borderRadius: '6px', border: '1px solid #cbd5e1' }} />
              <input placeholder="Example translation" value={newWord.example_translation} onChange={(e) => setNewWord({ ...newWord, example_translation: e.target.value })} style={{ padding: '8px', borderRadius: '6px', border: '1px solid #cbd5e1' }} />
              <button type="submit" style={{ gridColumn: '1 / -1', padding: '9px', background: 'var(--color-primary)', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: 700, cursor: 'pointer' }}>
                + Add Word Card
              </button>
            </form>

            <div style={{ maxHeight: '360px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {words.map((w) => (
                <div key={w.id} style={{ padding: '10px 12px', border: '1px solid var(--border-color)', borderRadius: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                  <div>
                    <div style={{ fontWeight: 700 }}>{w.word} {w.transliteration ? <span style={{ color: '#64748b', fontWeight: 500 }}>({w.transliteration})</span> : null}</div>
                    <div style={{ fontSize: '0.84rem', color: '#475569' }}>{w.meaning_en}</div>
                  </div>
                  <button type="button" onClick={() => handleDeleteWord(w.id)} style={{ background: '#FEE2E2', color: '#B91C1C', border: 'none', borderRadius: '6px', padding: '4px 9px', fontSize: '0.78rem', fontWeight: 700, cursor: 'pointer' }}>
                    Delete
                  </button>
                </div>
              ))}
              {words.length === 0 && <p style={{ color: '#94A3B8', fontSize: '0.88rem', margin: 0 }}>No words in this unit yet.</p>}
            </div>
          </div>

          {/* Right: Grammar Lesson Editor */}
          <div style={{ background: 'var(--bg-card)', borderRadius: '18px', border: '1px solid var(--border-color)', padding: '1.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <h3 style={{ margin: 0, fontSize: '1.15rem' }}>📐 Grammar / Unit Lesson JSON</h3>
              <button
                type="button"
                onClick={handleSaveLesson}
                style={{ padding: '8px 14px', background: '#4F46E5', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: 700, fontSize: '0.85rem', cursor: 'pointer' }}
              >
                Save Lesson
              </button>
            </div>
            <textarea
              rows={18}
              value={lessonJsonText}
              onChange={(e) => setLessonJsonText(e.target.value)}
              placeholder='{"title": "...", "summary": "...", "rules": [...], "tables": [...], "examples": [...], "tips": [...]}'
              style={{ width: '100%', fontFamily: 'monospace', fontSize: '0.82rem', padding: '12px', borderRadius: '10px', border: '1px solid #cbd5e1', boxSizing: 'border-box' }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
