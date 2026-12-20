#!/usr/bin/env node
/**
 * Verifikasi adapter pickup field motionGraphic + illustration dari plan Gemini.
 *
 * Usage:
 *   node scripts/verify-adapter-pickup.mjs src/data/plans/fresh-test.json
 *
 * Output:
 *   - Tabel 9 scene: MG type, illustration, source (Gemini vs fallback)
 *   - Hitung total: MG dari Gemini vs fallback quote, illustration valid vs skip
 *   - Pass/Fail: minimal 3 tipe MG berbeda, minimal 5 scene dengan illustration valid
 */
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';

const planPath = process.argv[2] || 'src/data/plans/fresh-test.json';
if (!fs.existsSync(planPath)) {
  console.error(`✗ Plan file tidak ditemukan: ${planPath}`);
  console.error('  Buat dulu dengan: paste output Gemini ke file tersebut di VS Code.');
  process.exit(2);
}

// Backup baduyScenes.json
const origPath = 'src/data/baduyScenes.json';
const backupPath = '/tmp/baduyScenes-before-fresh-test.json';
if (fs.existsSync(origPath)) {
  fs.copyFileSync(origPath, backupPath);
  console.log(`✓ backup baduyScenes.json -> ${backupPath}`);
}

// Parse plan (untuk tahu field mana yang Gemini berikan)
const plan = JSON.parse(fs.readFileSync(planPath, 'utf-8'));
const planPairs = plan.scene_pairs || [];
const planScenes = plan.scenes || [];
const isFullPlan = planScenes.length > 0;

console.log('');
console.log(`=== PLAN INPUT ===`);
console.log(`  folder: ${plan.folder_name || '-'}`);
console.log(`  topic:  ${plan.topic || '-'}`);
console.log(`  format: ${isFullPlan ? 'FULL (scenes[])' : 'SLIM (scene_pairs[])'}`);
console.log(`  scenes: ${planPairs.length} pairs, ${planScenes.length} scenes`);

// Info field dari plan — Gemini isi motionGraphic + illustration di mana?
let geminiMGCount = 0;
let geminiIllusCount = 0;
for (const p of planPairs) {
  if (p.motionGraphic) geminiMGCount++;
  if (p.illustration) geminiIllusCount++;
}
for (const s of planScenes) {
  if (s.motionGraphic) geminiMGCount++;
  if (s.illustration) geminiIllusCount++;
}
console.log('');
console.log(`=== GEMINI OUTPUT (sebelum adapter) ===`);
console.log(`  motionGraphic ada di plan: ${geminiMGCount}/${planPairs.length || planScenes.length}`);
console.log(`  illustration ada di plan:  ${geminiIllusCount}/${planPairs.length || planScenes.length}`);

if (geminiMGCount === 0 && geminiIllusCount === 0) {
  console.log('');
  console.log('⚠  Gemini TIDAK mengisi field motionGraphic/illustration.');
  console.log('   Kemungkinan snippet BAGIAN J belum di-paste ke chat Gemini, atau');
  console.log('   Gemini mengabaikannya. Coba paste snippet di docs/gemini-prompt-motion-illustration.txt');
  console.log('   dan minta Gemini regenerate plan.json.');
  process.exit(3);
}

// Jalankan adapter
console.log('');
console.log('=== RUN ADAPTER ===');
try {
  execSync(`node scripts/adapt-gemini-plan.mjs "${planPath}"`, { stdio: 'inherit' });
} catch (e) {
  console.error('✗ adapter gagal:', e.message);
  // restore
  if (fs.existsSync(backupPath)) fs.copyFileSync(backupPath, origPath);
  process.exit(4);
}

// Verify output
console.log('');
console.log('=== VERIFY PICKUP ===');
const scenes = JSON.parse(fs.readFileSync(origPath, 'utf-8'));

let mgFromGemini = 0, mgFallback = 0;
let illusValid = 0, illusSkip = 0;
const mgTypes = new Set();

for (const sc of scenes) {
  const mg = sc.motionGraphic;
  const il = sc.illustration;
  const mgType = mg?.type || '-';
  const isFallbackMG = mgType === 'quote' && mg?.text === `${sc.headline}${sc.accent ? ' · ' + sc.accent : ''}`.trim();
  if (isFallbackMG) mgFallback++;
  else mgFromGemini++;
  if (mgType && mgType !== '-') mgTypes.add(mgType);
  if (il) illusValid++; else illusSkip++;
  console.log(`  ${sc.id}: MG=${mgType.padEnd(12)} ${isFallbackMG ? '(fallback)' : '(Gemini) '} | illus=${il || '(skip)'}`);
}

console.log('');
console.log('=== SUMMARY ===');
console.log(`  MG dari Gemini : ${mgFromGemini}/${scenes.length}`);
console.log(`  MG fallback    : ${mgFallback}/${scenes.length}`);
console.log(`  Illustration   : ${illusValid} valid, ${illusSkip} skip`);
console.log(`  MG tipe unik   : ${mgTypes.size} (${[...mgTypes].join(', ')})`);

console.log('');
console.log('=== PASS/FAIL ===');
const passMG = mgFromGemini >= Math.ceil(scenes.length * 0.6);  // ≥60% dari Gemini
const passVariety = mgTypes.size >= 3;
const passIllus = illusValid >= 5;

if (passMG && passVariety && passIllus) {
  console.log(`✓ PASS: pickup OK, variasi cukup, illustration valid`);
  console.log(`  - MG Gemini ${mgFromGemini}/${scenes.length} (target ≥60%)`);
  console.log(`  - ${mgTypes.size} tipe MG unik (target ≥3)`);
  console.log(`  - ${illusValid} illustration valid (target ≥5)`);
  process.exit(0);
} else {
  console.log(`✗ NEEDS REVIEW:`);
  if (!passMG) console.log(`  - MG dari Gemini kurang: ${mgFromGemini}/${scenes.length}, target ≥${Math.ceil(scenes.length*0.6)}`);
  if (!passVariety) console.log(`  - Variasi MG tipe kurang: ${mgTypes.size}, target ≥3 (sekarang: ${[...mgTypes].join(', ')})`);
  if (!passIllus) console.log(`  - Illustration valid kurang: ${illusValid}, target ≥5`);
  console.log('');
  console.log(`  Data Abanjir asli di-backup di ${backupPath}.`);
  console.log(`  Restore dengan: cp ${backupPath} ${origPath}`);
  process.exit(1);
}
