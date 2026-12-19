#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';

const incoming = 'incoming';
const dstFootage = 'public/footage';
const dstImages = 'public/images';

const VIDEO = new Set(['.mp4', '.mov', '.webm', '.mkv', '.m4v']);
const IMAGE = new Set(['.jpg', '.jpeg', '.png', '.svg', '.webp', '.gif']);
const IGNORE = new Set(['plan.json', 'plan_state.json', 'clip_labels.json', 'transkrip.txt', 'Short_abanjir_bekasi.mp4', 'Short_banjir_bekasi.mp4']);

fs.mkdirSync(dstFootage, { recursive: true });
fs.mkdirSync(dstImages, { recursive: true });

function walk(dir) {
  let out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out = out.concat(walk(p));
    else out.push(p);
  }
  return out;
}

const files = walk(incoming);
if (!files.length) {
  console.log('⚠ incoming/ kosong. Upload Abanjir.zip ke folder ini dulu.');
  process.exit(0);
}

let moved = 0, skipped = 0;
for (const src of files) {
  const name = path.basename(src);
  if (IGNORE.has(name)) { skipped++; continue; }
  const ext = path.extname(name).toLowerCase();
  let dest = null;
  if (VIDEO.has(ext)) dest = path.join(dstFootage, name);
  else if (IMAGE.has(ext)) dest = path.join(dstImages, name);
  else { skipped++; continue; }

  fs.copyFileSync(src, dest);
  console.log(`  ✓ ${name} -> ${path.dirname(dest)}/`);
  moved++;
}

console.log(`\n=== SELESAI: ${moved} dipindah, ${skipped} dilewati ===`);
console.log('footage:', fs.readdirSync(dstFootage).join(', '));
console.log('images :', fs.readdirSync(dstImages).join(', '));
