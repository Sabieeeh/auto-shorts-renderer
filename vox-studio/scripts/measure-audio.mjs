import fs from 'node:fs';
import { execSync } from 'node:child_process';
import path from 'node:path';

const dir = 'public/audio/baduy';
const out = 'src/data/baduyDurations.json';
const files = fs.readdirSync(dir).filter(f => f.endsWith('.mp3')).sort();
const result = {};
for (const f of files) {
  const id = path.basename(f, '.mp3');
  const raw = execSync(
    `ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "${path.join(dir, f)}"`
  ).toString().trim();
  result[id] = Math.round(parseFloat(raw) * 100) / 100;
}
fs.writeFileSync(out, JSON.stringify(result, null, 2) + '\n');
console.log('✓ wrote', out);
console.log(result);
