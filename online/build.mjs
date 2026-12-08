import { cp, mkdir, access } from 'node:fs/promises';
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
console.log('Built the full online application with the existing retinal model and assistant.');
