
import fs from 'node:fs';
import path from 'node:path';
import { build } from 'esbuild';
const root = process.cwd();
const src = path.join(root, 'node_modules/monaco-editor/min/vs');
const dest = path.join(root, 'static/vendor/monaco/vs');
if (!fs.existsSync(src)) throw new Error('Monaco files missing; run npm install first.');
fs.mkdirSync(path.dirname(dest), { recursive: true });
fs.cpSync(src, dest, { recursive: true });
await build({
  entryPoints: [path.join(root, 'static/src/collab-entry.js')],
  bundle: true, format: 'esm', platform: 'browser', target: ['es2020'],
  outfile: path.join(root, 'static/vendor/collab.bundle.js')
});
console.log('Local vendor assets ready.');
