import { cp, mkdir, access, readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));
const frontend = path.join(root, '../app/frontend');
const runtime = path.join(root, '_runtime/app');
const windows = process.platform === 'win32';
const executable = windows ? process.execPath : 'npm';
const prefix = windows ? [path.join(path.dirname(process.execPath), 'node_modules/npm/bin/npm-cli.js')] : [];
for (const args of [['ci'], ['run', 'build', '--', '--outDir', path.join(root, 'public'), '--emptyOutDir']]) {
  const result = spawnSync(executable, [...prefix, ...args], {cwd: frontend, env: {...process.env, VITE_HOSTED_APP: 'true'}, stdio: 'inherit'});
  if (result.status !== 0) process.exit(result.status || 1);
}
await mkdir(runtime, {recursive: true});
await cp(path.join(root, '../app/backend'), path.join(runtime, 'backend'), {
  recursive: true, filter: source => !/(?:^|[/\\])(?:__pycache__|\.runtime|node_modules)(?:[/\\]|$)|\.(?:db|sqlite3?|pyc)$/.test(source),
});
// Exact implementation source is retained privately for assistant source gates.
await cp(path.join(frontend, 'src'), path.join(runtime, 'frontend/src'), {recursive: true});
await access(path.join(runtime, 'backend/models/weighted_best_model.pth'));
// scikit-image loads .pyi files at runtime via lazy_loader.attach_stub.
// Vercel strips dependency stubs; explicitly restore the exact pinned files
// into its vendor destination, without replacing any implementation modules.
const support = path.join(root, 'runtime-support/skimage-stubs');
const manifest = JSON.parse(await readFile(path.join(support, 'manifest.json'), 'utf8'));
const requirements = await readFile(path.join(root, 'requirements.txt'), 'utf8');
if (!requirements.split(/\r?\n/).includes(`scikit-image==${manifest.version}`)) throw Error('Update runtime stubs for the pinned scikit-image version.');
for (const entry of manifest.files) {
  if (!entry.path.endsWith('.pyi') || entry.path.includes('..')) throw Error('Invalid runtime-support path.');
  const source = path.join(support, entry.path);
  if (createHash('sha256').update(await readFile(source)).digest('hex') !== entry.sha256) throw Error('Runtime-support hash mismatch.');
  const destination = path.join(root, '_vendor/skimage', entry.path);
  await mkdir(path.dirname(destination), {recursive: true});
  await cp(source, destination);
}
console.log('Built the full online application with the existing retinal model and assistant.');
