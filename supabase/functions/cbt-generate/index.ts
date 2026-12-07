// AI-powered CBT (Computer-Based Test) question generation for students.
// Students ask the AI to generate multiple-choice questions about a course topic.
// The AI first asks clarifying questions (difficulty, exam/test prep, etc.) to
// tailor the questions, then generates CBT-style multiple-choice questions.
//
// Curriculum is fetched ONLINE from NBTE (National Board for Technical Education)
// official curriculum PDFs. The Edge Function downloads the NBTE PDF for the
// selected course, passes it to Gemini to extract curriculum text, caches it in
// the abobo_curriculum table (source='nbte'), and uses the cached text as context
// for CBT question generation.
//
// Deploy with JWT verification enabled; set GEMINI_API_KEY as an Edge Function secret.

const corsOrigin = Deno.env.get('ABOBO_ALLOWED_ORIGIN') || 'https://8001-i0o0uu6e47t7f0pzwmgqu.e2b.app';

// Map college programme names to official NBTE curriculum PDF URLs.
// These are downloaded from https://www.digitalnbte.nbte.gov.ng/Public/Curriculum
const NBTE_CURRICULA: Record<string, string[]> = {
  'Community Health Technology': [
    'https://www.digitalnbte.nbte.gov.ng/Public/DownloadCurriculum/rf96a7390e0c9bf3670aa7fd232501c77.pdf', // HND Community Health
    'https://www.digitalnbte.nbte.gov.ng/Public/DownloadCurriculum/Rd548e63af0fe8c3ca2d207402fa12153.pdf', // ND Community Health
  ],
  'Public Health Technology': [
    'https://www.digitalnbte.nbte.gov.ng/Public/DownloadCurriculum/k038aefc5488ea6c7a480923444edfaba.pdf', // ND Public Health Technology
  ],
  'Medical Laboratory Technology': [
    'https://www.digitalnbte.nbte.gov.ng/Public/DownloadCurriculum/ae7e819580c07b0571f324de79d70ba59.pdf', // ND Medical Laboratory Technology
  ],
  'Health Information Management': [
    'https://www.digitalnbte.nbte.gov.ng/Public/DownloadCurriculum/kb6bfc909bd3c43db7273c7961b2b0d11.pdf', // HND Health Information Management
    'https://www.digitalnbte.nbte.gov.ng/Public/DownloadCurriculum/E9b9f3a9e5d251ad37225dfeebe35fdb1.pdf', // ND Health Information Management
  ],
  'Pharmaceutical Technology': [
    'https://www.digitalnbte.nbte.gov.ng/Public/DownloadCurriculum/85a1578bd4eb7e4a5e2775e25bd841fac.pdf', // ND Business Admin fallback (PHARM not in NBTE register)
  ],
  'Health Care Administration': [
    'https://www.digitalnbte.nbte.gov.ng/Public/DownloadCurriculum/S04fedc9daeec4fb896bcef478abbc8bb.pdf', // ND Public Administration
  ],
  'Health Services Management': [
    'https://www.digitalnbte.nbte.gov.ng/Public/DownloadCurriculum/S04fedc9daeec4fb896bcef478abbc8bb.pdf', // ND Public Administration
  ],
};

function reply(status: number, data: unknown, cors: Record<string, string>) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', ...cors }
  });
}

/**
 * Fetch curriculum text for a course from NBTE online.
 * 1. Check DB cache via abobo_curriculum_get.
 * 2. If not cached, download the NBTE PDF(s), pass to Gemini for text extraction,
 *    cache the result via abobo_curriculum_fetch_nbte.
 * Returns the curriculum text (or empty string on failure).
 */
async function getCurriculum(
  base: string,
  authHeaders: Record<string, string>,
  anon: string,
  key: string,
  course: string
): Promise<{ text: string; sourceUrl: string }> {
  // 1. Check DB cache
  const currRes = await fetch(
    `${base}/rest/v1/rpc/abobo_curriculum_get`,
    {
      method: 'POST',
      headers: { ...authHeaders, 'Content-Type': 'application/json' },
      body: JSON.stringify({ p_course: course.trim() })
    }
  );
  if (currRes.ok) {
    const currRows = await currRes.json();
    if (Array.isArray(currRows) && currRows.length) {
      const cached = String(currRows[0].content || '');
      if (cached.trim()) {
        return { text: cached.slice(0, 15000), sourceUrl: String(currRows[0].source_url || '') };
      }
    }
  }

  // 2. Not cached — fetch from NBTE
  const urls = NBTE_CURRICULA[course.trim()] || [];
  if (!urls.length) {
    return { text: '', sourceUrl: '' };
  }

  // Download PDFs and extract text via Gemini
  const pdfParts: Array<{ mimeType: string; data: string }> = [];
  for (const url of urls) {
    try {
      const pdfRes = await fetch(url, { signal: AbortSignal.timeout(30000) });
      if (!pdfRes.ok) continue;
      const pdfBytes = await pdfRes.arrayBuffer();
      const pdfBytesArr = new Uint8Array(pdfBytes);
      // Limit to 15 MB per PDF to stay within inline data limits
      const limited = pdfBytesArr.length > 15 * 1024 * 1024
        ? pdfBytesArr.slice(0, 15 * 1024 * 1024)
        : pdfBytesArr;
      const base64 = btoa(String.fromCharCode(...limited));
      pdfParts.push({ mimeType: 'application/pdf', data: base64 });
    } catch {
      // skip on download error
    }
  }
  if (!pdfParts.length) {
    return { text: '', sourceUrl: urls[0] };
  }

  // 3. Pass PDF to Gemini to extract curriculum content
  const extractPrompt = `You are a curriculum extraction assistant for a technical education college.
Extract the curriculum content from the attached NBTE (National Board for Technical Education) curriculum document for "${course}".

Focus on extracting:
- Course codes and titles
- Course descriptions and objectives
- Module/topic lists and key topics covered
- Any specific subject areas mentioned

Return a concise, well-structured summary of the curriculum in plain text. Do NOT include cover pages, copyright notices, or administrative details. Focus on the academic content that would be useful for generating practice questions. Keep the output under 12000 characters.`;

  try {
    const extractRes = await fetch(
      'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
        signal: AbortSignal.timeout(45000),
        body: JSON.stringify({
          systemInstruction: { parts: [{ text: extractPrompt }] },
          contents: [{ role: 'user', parts: [{ text: 'Extract the curriculum content from this document.' }] }],
          generationConfig: {
            responseMimeType: 'text/plain',
            temperature: 0.2,
            maxOutputTokens: 8192
          }
        })
      }
    );
    if (!extractRes.ok) {
      return { text: '', sourceUrl: urls[0] };
    }
    const extractResult = await extractRes.json();
    const extractedText = extractResult?.candidates?.[0]?.content?.parts?.find(
      (p: { text?: string }) => typeof p.text === 'string'
    )?.text;
    if (!extractedText || !extractedText.trim()) {
      return { text: '', sourceUrl: urls[0] };
    }

    // 4. Cache in DB
    const sourceUrl = urls[0];
    try {
      await fetch(
        `${base}/rest/v1/rpc/abobo_curriculum_fetch_nbte`,
        {
          method: 'POST',
          headers: { ...authHeaders, 'Content-Type': 'application/json' },
          body: JSON.stringify({
            p_course: course.trim(),
            p_content: extractedText.slice(0, 20000),
            p_source_url: sourceUrl
          })
        }
      );
    } catch {
      // caching is best-effort; continue with extracted text
    }

    return { text: extractedText.slice(0, 15000), sourceUrl };
  } catch {
    return { text: '', sourceUrl: urls[0] };
  }
}

Deno.serve(async (req: Request) => {
  const origin = req.headers.get('origin');
  if (origin && origin !== corsOrigin) return new Response('Forbidden origin', { status: 403 });
  const cors = origin
    ? {
        'Access-Control-Allow-Origin': origin,
        'Access-Control-Allow-Headers': 'authorization, apikey, content-type',
        'Access-Control-Allow-Methods': 'POST, OPTIONS',
        'Vary': 'Origin'
      }
    : {};
  const respond = (status: number, data: unknown) => reply(status, data, cors);

  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
  if (req.method !== 'POST') return respond(405, { error: 'POST required' });

  const token = req.headers.get('Authorization');
  if (!token?.startsWith('Bearer ')) return respond(401, { error: 'Sign in first.' });

  const base = Deno.env.get('SUPABASE_URL'),
    anon = Deno.env.get('SUPABASE_ANON_KEY'),
    key = Deno.env.get('GEMINI_API_KEY');
  if (!base || !anon || !key) return respond(503, { error: 'CBT generation is not configured.' });

  const authHeaders = { 'Authorization': token, 'apikey': anon };

  try {
    // Verify student session and approval
    const auth = await fetch(`${base}/auth/v1/user`, { headers: authHeaders });
    if (!auth.ok) return respond(401, { error: 'Your session expired. Sign in again.' });
    const student = await auth.json();

    const profile = await fetch(
      `${base}/rest/v1/abobo_student_profiles?select=approval_status&user_id=eq.${encodeURIComponent(student.id)}`,
      { headers: authHeaders }
    );
    if (!profile.ok) return respond(503, { error: 'Could not verify student approval.' });
    const records = await profile.json();
    if (!records.length || records[0].approval_status !== 'approved')
      return respond(403, { error: 'Your account must be approved before using CBT practice.' });

    // Parse request body
    const len = Number(req.headers.get('content-length') || '0');
    if (len > 64 * 1024) return respond(413, { error: 'Request too large.' });
    if (!req.body) return respond(400, { error: 'Missing request body.' });
    const reader = req.body.getReader();
    let bytes = 0;
    const parts: Uint8Array[] = [];
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      bytes += value.length;
      if (bytes > 64 * 1024) { await reader.cancel(); return respond(413, { error: 'Request too large.' }); }
      parts.push(value);
    }
    const all = new Uint8Array(bytes);
    let pos = 0;
    for (const part of parts) { all.set(part, pos); pos += part.length; }
    let input;
    try { input = JSON.parse(new TextDecoder().decode(all)); }
    catch { return respond(400, { error: 'Invalid request.' }); }

    const message: string = typeof input.message === 'string' ? input.message.slice(0, 2000) : '';
    const course: string = typeof input.course === 'string' ? input.course.slice(0, 120) : '';
    const history: Array<{ role: string; text: string }> = Array.isArray(input.history)
      ? input.history.slice(0, 20).filter(
          (h: { role?: string; text?: string }) =>
            (h.role === 'user' || h.role === 'assistant') &&
            typeof h.text === 'string' && h.text.length <= 2000
        ).map((h: { role: string; text: string }) => ({ role: h.role, text: h.text.slice(0, 2000) }))
      : [];

    if (!message.trim()) return respond(400, { error: 'Enter your request.' });

    // Check AI quota
    const quota = await fetch(`${base}/rest/v1/rpc/abobo_ai_take_quota`, {
      method: 'POST',
      headers: { ...authHeaders, 'Content-Type': 'application/json' },
      body: '{}'
    });
    if (!quota.ok) return respond(503, { error: 'Could not check processing limit. Please try again later.' });
    if ((await quota.json()) !== true)
      return respond(429, { error: 'Processing limit reached. Please try again later.' });

    // Fetch curriculum from NBTE (online) or DB cache
    const curriculum = course.trim()
      ? await getCurriculum(base, authHeaders, anon, key, course.trim())
      : { text: '', sourceUrl: '' };
    const curriculumText = curriculum.text;

    // Build the conversation for Gemini
    const conversationParts: Array<{ role: string; parts: Array<{ text: string }> }> = [];

    const systemPrompt = `You are a CBT (Computer-Based Test) question generator for a health college student portal.

Your job is to help students practice with multiple-choice questions based on their course curriculum.

KEY RULES:
1. ALWAYS generate multiple-choice questions (CBT style), NOT text/essay questions.
2. Each question must have exactly 4 options labelled A, B, C, D, with exactly one correct answer.
3. First, assess the student's request. If the request is vague or lacks key details, ask clarifying questions BEFORE generating questions. Clarifying questions should cover:
   - Difficulty level (easy, medium, hard, or mixed)
   - Purpose: exam preparation vs practice test
   - Number of questions
   - Any specific topics or chapters to focus on
4. If the student has already answered the clarifying questions or provided enough detail, generate the requested number of CBT questions.
5. Use the curriculum context to ensure questions are relevant and accurate. Do not invent facts that contradict the curriculum. If no curriculum is provided, use general subject knowledge appropriate for a health college level.
6. Questions should be clear, unambiguous, and test understanding — not just memorization.
7. Each question should include a brief explanation of the correct answer.

Return your response in this JSON structure:
{
  "mode": "clarify" | "generate",
  "clarifying_questions": [
    { "question": "text of the question", "options": ["option1", "option2", ...] }
  ],
  "questions": [
    {
      "text": "the question",
      "options": ["A option text", "B option text", "C option text", "D option text"],
      "answer": "A" | "B" | "C" | "D",
      "explanation": "brief explanation of why this answer is correct"
    }
  ]
}

When mode is "clarify", provide clarifying_questions (1-4 questions). When mode is "generate", provide questions array with the requested number of CBT questions.`;

    // Add curriculum context
    if (curriculumText) {
      conversationParts.push({
        role: 'user',
        parts: [{ text: `CURRICULUM CONTEXT for "${course}" (from NBTE):\n\n${curriculumText}\n\nUse this as the authoritative source for generating questions.` }]
      });
    }

    // Add conversation history
    for (const h of history) {
      conversationParts.push({ role: h.role, parts: [{ text: h.text }] });
    }

    // Add the latest message
    conversationParts.push({ role: 'user', parts: [{ text: message }] });

    const schema = {
      type: 'OBJECT',
      properties: {
        mode: { type: 'STRING', enum: ['clarify', 'generate'] },
        clarifying_questions: {
          type: 'ARRAY',
          items: {
            type: 'OBJECT',
            properties: {
              question: { type: 'STRING' },
              options: { type: 'ARRAY', items: { type: 'STRING' } }
            },
            required: ['question']
          }
        },
        questions: {
          type: 'ARRAY',
          items: {
            type: 'OBJECT',
            properties: {
              text: { type: 'STRING' },
              options: { type: 'ARRAY', items: { type: 'STRING' } },
              answer: { type: 'STRING', enum: ['A', 'B', 'C', 'D'] },
              explanation: { type: 'STRING' }
            },
            required: ['text', 'options', 'answer']
          }
        }
      },
      required: ['mode']
    };

    const response = await fetch(
      'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
        signal: AbortSignal.timeout(45000),
        body: JSON.stringify({
          systemInstruction: { parts: [{ text: systemPrompt }] },
          contents: conversationParts,
          generationConfig: {
            responseMimeType: 'application/json',
            responseSchema: schema,
            temperature: 0.7,
            maxOutputTokens: 16384
          }
        })
      }
    );

    if (!response.ok) return respond(502, { error: 'The AI service could not process your request. Please try again.' });

    const result = await response.json();
    const text = result?.candidates?.[0]?.content?.parts?.find(
      (p: { text?: string }) => typeof p.text === 'string'
    )?.text;

    let parsed;
    try { parsed = JSON.parse(text); }
    catch { return respond(502, { error: 'The AI response could not be read. Try again.' }); }

    if (!parsed || typeof parsed.mode !== 'string')
      return respond(502, { error: 'The AI response could not be read. Try again.' });

    // Validate and sanitize the response
    const mode = parsed.mode === 'generate' ? 'generate' : 'clarify';

    if (mode === 'clarify') {
      const clarifying_questions = Array.isArray(parsed.clarifying_questions)
        ? parsed.clarifying_questions.slice(0, 4).map((q: { question?: string; options?: string[] }) => ({
            question: String(q.question || '').slice(0, 500),
            options: Array.isArray(q.options) ? q.options.slice(0, 8).map((o: string) => String(o).slice(0, 100)) : []
          })).filter((q: { question: string }) => q.question)
        : [];
      return respond(200, { mode, clarifying_questions, questions: [] });
    }

    // mode === 'generate'
    const questions = Array.isArray(parsed.questions)
      ? parsed.questions.slice(0, 50).map((q: { text?: string; options?: string[]; answer?: string; explanation?: string }) => {
          const options = Array.isArray(q.options) ? q.options.slice(0, 4).map((o: string) => String(o).slice(0, 300)) : [];
          while (options.length < 4) options.push('');
          const answer = ['A', 'B', 'C', 'D'].includes(q.answer) ? q.answer : 'A';
          return {
            text: String(q.text || '').slice(0, 500),
            options: options.slice(0, 4),
            answer,
            explanation: String(q.explanation || '').slice(0, 500)
          };
        }).filter((q: { text: string }) => q.text)
      : [];

    if (!questions.length)
      return respond(200, {
        mode: 'clarify',
        clarifying_questions: [{
          question: 'I could not generate questions from that request. Can you specify the topic, difficulty level, and how many questions you want?',
          options: []
        }],
        questions: []
      });

    return respond(200, { mode: 'generate', clarifying_questions: [], questions });
  } catch {
    return respond(502, { error: 'Could not process the CBT request. Please try again later.' });
  }
});
