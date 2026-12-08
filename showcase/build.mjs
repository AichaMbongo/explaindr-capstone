import { mkdir, copyFile, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(root, 'dist');
await mkdir(path.join(out, 'assets'), { recursive: true });
for (const file of ['index.html', 'styles.css', 'app.js', 'favicon.svg']) {
  await copyFile(path.join(root, file), path.join(out, file));
}
for (const file of ['explaindr-overview.png', 'visual-explanations.png', 'assistant-answers.png', 'dataset-audit.png', 'testing-overview.png']) {
  await copyFile(path.join(root, '..', 'figures', file), path.join(out, 'assets', file));
}
await copyFile(path.join(root, '..', 'app', 'frontend', 'public', 'hero-eye.png'), path.join(out, 'assets', 'eye-examination.png'));
const library = JSON.parse(await readFile(path.join(root, '..', 'app', 'backend', 'chatbot', 'data', 'answer_library.json'), 'utf8'));
const answers = library.entries.filter(entry => ['R013', 'R014'].includes(entry.id)).map(entry => ({
  id: entry.id, question: entry.question, questions: entry.questions, answer: entry.expected_answer,
  sources: entry.source_reference.map(id => ({ id, title: library.sources[id].title,
    url: id === 'APP-INFERENCE' ? 'https://github.com/AichaMbongo/explaindr-capstone/blob/main/app/backend/inference.py' : library.sources[id].url }))
}));
if (answers.length !== 2 || answers.some(row => !row.answer || !row.sources.length)) throw new Error('Supported preview answers missing');
await writeFile(path.join(out, 'answers.json'), JSON.stringify({ release: library.release, answers }, null, 2));
console.log('Built static ExplainDR showcase with five project figures and two source-backed preview answers.');
