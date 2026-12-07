// End-to-end CBT test: login as approved test student, call the cbt-generate
// edge function, drive the clarify -> answer -> generate flow, and validate
// the returned questions. Uses only Node built-ins (https + fetch).

const BASE = 'https://mhrbgoriltfglfatudey.supabase.co';
const ANON = 'sb_publishable_ktiw6Ul7DoA-zl2FQUvh9A_SORSNp2-';
const EMAIL = 'test.student@abobohealthcollege.edu.ng';
const PASS = 'TestStudent1!';

function log(...a) { console.log(...a); }
function fail(msg) { console.error('FAIL: ' + msg); process.exitCode = 1; }

async function getToken() {
  const r = await fetch(`${BASE}/auth/v1/token?grant_type=password`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'apikey': ANON },
    body: JSON.stringify({ email: EMAIL, password: PASS })
  });
  const d = await r.json();
  if (!r.ok || !d.access_token) throw Error('Login failed: ' + JSON.stringify(d));
  return d.access_token;
}

function callCbt(token, body) {
  return fetch(`${BASE}/functions/v1/cbt-generate`, {
    method: 'POST',
    headers: {
      'Authorization': 'Bearer ' + token,
      'apikey': ANON,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(body)
  });
}

function validateQuestions(qs, label) {
  const problems = [];
  if (!Array.isArray(qs)) { problems.push('not an array'); return problems; }
  qs.forEach((q, i) => {
    if (!q.text || !q.text.trim()) problems.push(`Q${i + 1}: missing text`);
    if (!Array.isArray(q.options) || q.options.length !== 4)
      problems.push(`Q${i + 1}: expected 4 options, got ${Array.isArray(q.options) ? q.options.length : 'n/a'}`);
    if (!['A', 'B', 'C', 'D'].includes(q.answer))
      problems.push(`Q${i + 1}: invalid answer "${q.answer}"`);
    if (!q.explanation || !q.explanation.trim())
      problems.push(`Q${i + 1}: missing explanation`);
  });
  if (problems.length) {
    log(`  ${label}: ${problems.length} problem(s):`);
    problems.forEach(p => log('    - ' + p));
  } else {
    log(`  ${label}: all ${qs.length} questions valid (4 options + answer + explanation) ✓`);
  }
  return problems;
}

(async () => {
  log('=== CBT End-to-End Test ===\n');
  // 1. Login
  const token = await getToken();
  log('1. Login as approved test student: SUCCESS (token issued)');

  const history = [];
  let clarifyCount = 0;
  let attempt = 0;
  let questions = null;

  // 2. First request — likely triggers clarify mode
  log('\n2. Requesting CBT questions (topic: stomach, course: Community Health Technology)');
  let r = await callCbt(token, { message: 'Generate 10 questions about the stomach', course: 'Community Health Technology', history });
  let d = await r.json();
  log(`   HTTP ${r.status} — mode: ${d.mode}`);

  // Drive the clarify/generate loop (max 4 rounds)
  while (d.mode === 'clarify' && clarifyCount < 4) {
    clarifyCount++;
    history.push({ role: 'user', text: 'Generate 10 questions about the stomach' });
    history.push({ role: 'assistant', text: d.clarifying_questions.map(q => q.question).join(' | ') });

    // Auto-answer the clarifying questions with sensible defaults
    const answers = d.clarifying_questions.map((q, i) => {
      const qText = q.question.toLowerCase();
      if (qText.includes('difficult') || qText.includes('level')) return 'Mixed';
      if (qText.includes('number') || qText.includes('how many')) return '10';
      if (qText.includes('exam') || qText.includes('test') || qText.includes('purpose')) return 'Exam preparation';
      if (qText.includes('topic') || qText.includes('chapter') || qText.includes('subject')) return 'Stomach and digestive health';
      return '10';
    }).join('; ');
    const summary = d.clarifying_questions.map((q, i) => `${q.question}: ${answers.split(';')[i]}`).join('\n');
    history.push({ role: 'user', text: 'My answers: ' + summary });
    log(`   Round ${clarifyCount}: answering ${d.clarifying_questions.length} clarifying question(s)`);

    attempt++;
    r = await callCbt(token, { message: 'Here are my answers. Please generate the CBT questions now.', course: 'Community Health Technology', history });
    d = await r.json();
    log(`   HTTP ${r.status} — mode: ${d.mode}`);
    if (d.mode === 'generate') {
      questions = d.questions;
      break;
    }
  }

  // 3. Validate generated questions
  if (d.mode === 'generate' && Array.isArray(d.questions) && d.questions.length) {
    questions = d.questions;
    log(`\n3. Generation SUCCESS — ${d.questions.length} questions returned`);
    const problems = validateQuestions(d.questions, 'Generated questions');
    if (problems.length) {
      fail('Question validation failed');
    } else {
      log('   Sample question:');
      log('   Q1: ' + d.questions[0].text);
      d.questions[0].options.forEach((o, i) => log('      ' + ['A', 'B', 'C', 'D'][i] + '. ' + o));
      log('   Correct answer: ' + d.questions[0].answer);
    }
  } else {
    fail(`CBT did not produce questions. Final mode: ${d.mode}, questions: ${JSON.stringify(d.questions || []).slice(0, 200)}, error: ${d.error || 'none'}`);
  }

  // 4. Verify no-auth rejection
  log('\n4. Security check: calling without token');
  const noAuth = await fetch(`${BASE}/functions/v1/cbt-generate`, {
    method: 'POST',
    headers: { 'apikey': ANON, 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: 'Generate 5 questions', course: '', history: [] })
  });
  log(`   HTTP ${noAuth.status} (expected 401) ${noAuth.status === 401 ? '✓' : '✗'}`);
  if (noAuth.status !== 401) fail('Unauthorized call was not rejected');

  log('\n=== CBT E2E Test complete ===');
  if (process.exitCode) log('RESULT: FAIL'); else log('RESULT: PASS');
})().catch(e => { console.error('ERROR:', e.message); process.exitCode = 1; });
